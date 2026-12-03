"""Log messages: problems are logged once, clearly, with what to do next."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
import logging

import aiohttp
from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.deseuri_cluj.api import (
    SEARCH_URL,
    DeseuriClient,
    DeseuriConnectionError,
    DeseuriParseError,
    describe_error,
    excerpt,
    parse_results,
)
from custom_components.deseuri_cluj.const import (
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    ISSUES_URL,
)
from custom_components.deseuri_cluj.coordinator import RETRY_INTERVAL, _minutes

from .conftest import HEADER, FakeSite, render_html, row

AddEntry = Callable[..., Awaitable[MockConfigEntry]]
LOGGER = "custom_components.deseuri_cluj"


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _messages(caplog: pytest.LogCaptureFixture, level: int) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelno == level]


# --- helpers ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("err", "text"),
    [
        (TimeoutError(), "no answer within 30 seconds"),
        (aiohttp.ServerTimeoutError(), "no answer within 30 seconds"),
        (aiohttp.ClientConnectionError(), "ClientConnectionError"),
        (aiohttp.ClientConnectionError("Connection reset"), "ClientConnectionError: Connection reset"),
        (aiohttp.ClientPayloadError("  "), "ClientPayloadError"),
    ],
)
def test_describe_error(err: BaseException, text: str) -> None:
    assert describe_error(err) == text


def test_excerpt() -> None:
    assert excerpt("  <html>\n  <body> Mentenanta </body>") == "<html> <body> Mentenanta </body>"
    long = excerpt("x" * 500)
    assert len(long) == 150
    assert long.endswith("…")


@pytest.mark.parametrize(
    ("delta", "text"),
    [
        (timedelta(minutes=30), "30 minutes"),
        (timedelta(hours=1), "1 hour"),
        (timedelta(hours=24), "24 hours"),
        (timedelta(minutes=90), "90 minutes"),
    ],
)
def test_minutes(delta: timedelta, text: str) -> None:
    assert _minutes(delta) == text


# --- site client messages ------------------------------------------------------------


@pytest.fixture
async def client(hass: HomeAssistant, aioclient_mock) -> DeseuriClient:
    return DeseuriClient(async_get_clientsession(hass))


async def test_timeout_message(client: DeseuriClient, site: FakeSite) -> None:
    site.exc = TimeoutError()
    with pytest.raises(DeseuriConnectionError) as err:
        await client.search("orastiei")
    assert str(err.value) == (
        "could not reach e-primariaclujnapoca.ro (no answer within 30 seconds)"
    )


async def test_connection_error_message(client: DeseuriClient, site: FakeSite) -> None:
    site.exc = aiohttp.ClientConnectionError("Name or service not known")
    with pytest.raises(DeseuriConnectionError) as err:
        await client.search("orastiei")
    assert str(err.value) == (
        "could not reach e-primariaclujnapoca.ro "
        "(ClientConnectionError: Name or service not known)"
    )


async def test_server_error_message(client: DeseuriClient, site: FakeSite) -> None:
    site.status = 503
    with pytest.raises(DeseuriConnectionError) as err:
        await client.search("orastiei")
    assert str(err.value) == (
        "e-primariaclujnapoca.ro answered HTTP 503 "
        "(a problem on the city's server; usually temporary)"
    )


async def test_redirect_message(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(
        SEARCH_URL, status=302, headers={"Location": "https://elsewhere.example/login"}
    )
    client = DeseuriClient(async_get_clientsession(hass))
    with pytest.raises(DeseuriConnectionError) as err:
        await client.search("orastiei")
    assert str(err.value) == (
        "e-primariaclujnapoca.ro answered HTTP 302 "
        "(a redirect to https://elsewhere.example/login, which is not followed)"
    )


async def test_status_message_includes_reason() -> None:
    from custom_components.deseuri_cluj.api import _status_message

    class Resp:
        status = 404
        reason = "Not Found"
        headers: dict[str, str] = {}

    assert _status_message(Resp()) == "e-primariaclujnapoca.ro answered HTTP 404 Not Found"  # type: ignore[arg-type]


def test_parse_error_message() -> None:
    with pytest.raises(DeseuriParseError) as err:
        parse_results("<html>\n<body>Site in mentenanta</body></html>")
    message = str(err.value)
    assert "page format may have changed" in message
    assert "starting with: '<html> <body>Site in mentenanta</body></html>'" in message
    assert ISSUES_URL in message


async def test_debug_log_per_request(
    client: DeseuriClient, site: FakeSite, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    await client.search("Orăștiei")
    [line] = [m for m in _messages(caplog, logging.DEBUG) if m.startswith("Search")]
    assert line.startswith("Search 'orastiei': HTTP 200, ")
    assert ", 3 rows, " in line

    site.exc = TimeoutError()
    with pytest.raises(DeseuriConnectionError):
        await client.search("orastiei")
    assert any("Search 'orastiei' failed after" in m for m in _messages(caplog, logging.DEBUG))

    site.exc = None
    site.status = 500
    with pytest.raises(DeseuriConnectionError):
        await client.search("orastiei")
    assert any(
        m == "Search 'orastiei' failed: e-primariaclujnapoca.ro answered HTTP 500 "
        "(a problem on the city's server; usually temporary)"
        for m in _messages(caplog, logging.DEBUG)
    )


# --- table layout ---------------------------------------------------------------------


def test_changed_columns_warn_once(caplog: pytest.LogCaptureFixture) -> None:
    html = render_html([row()]).replace("Zi colectare reciclabil - Sticla", "Zi colectare textile")
    parse_results(html)
    parse_results(html)
    [warning] = _messages(caplog, logging.WARNING)
    assert "The columns of the schedule table on e-primariaclujnapoca.ro have changed" in warning
    assert "'zi colectare textile'" in warning
    assert ISSUES_URL in warning


def test_expected_columns_do_not_warn(caplog: pytest.LogCaptureFixture) -> None:
    parse_results(render_html([row()]))
    assert _messages(caplog, logging.WARNING) == []
    assert len(HEADER) == 8


def test_short_rows_are_logged_at_debug(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    html = render_html([row()]).replace("</table>", "<tr><td>Nu exista</td></tr></table>")
    assert len(parse_results(html)) == 1
    assert any(
        "Skipped 1 table rows with fewer than 8 cells, e.g. ['Nu exista']" in m
        for m in _messages(caplog, logging.DEBUG)
    )


# --- refresh problems -----------------------------------------------------------------


async def test_outage_is_logged_once_and_recovery_is_logged(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await add_entry("Str. Orastiei", "CS", 0)
    site.exc = TimeoutError()
    for _ in range(4):
        await _tick(hass, freezer, DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))

    errors = [m for m in _messages(caplog, logging.ERROR) if "schedule data" in m]
    assert errors == [
        "Error fetching Str. Orastiei (CS) schedule data: could not reach "
        "e-primariaclujnapoca.ro (no answer within 30 seconds). The calendars keep "
        "showing the last known schedule; next try in 30 minutes"
    ]

    site.exc = None
    await _tick(hass, freezer, RETRY_INTERVAL + timedelta(seconds=1))
    infos = _messages(caplog, logging.INFO)
    assert "Fetching Str. Orastiei (CS) schedule data recovered" in infos
    assert (
        "Str. Orastiei (CS): e-primariaclujnapoca.ro answers again; the schedule is up to date"
        in infos
    )


async def test_retry_sooner_after_failure(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    coordinator = entry.runtime_data
    site.exc = TimeoutError()
    await _tick(hass, freezer, DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    assert coordinator.update_interval == RETRY_INTERVAL
    assert coordinator.degraded

    site.exc = None
    queries = len(site.queries)
    await _tick(hass, freezer, RETRY_INTERVAL + timedelta(seconds=1))
    assert len(site.queries) > queries
    assert coordinator.update_interval == DEFAULT_UPDATE_INTERVAL
    assert not coordinator.degraded


async def test_retry_never_slower_than_configured(
    hass: HomeAssistant, site: FakeSite, freezer: FrozenDateTimeFactory
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Str. Orastiei (CS)",
        unique_id="CS|Str. Orastiei|0",
        data={"street": "Str. Orastiei", "client_type": "CS", "variant": 0},
        options={CONF_UPDATE_INTERVAL: 1},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    site.exc = TimeoutError()
    await _tick(hass, freezer, timedelta(hours=1, seconds=1))
    assert entry.runtime_data.update_interval == min(RETRY_INTERVAL, timedelta(hours=1))


async def test_site_down_at_startup_uses_saved_schedule(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    site.exc = TimeoutError()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.data.residual_days == "Joi"
    assert hass.states.get("calendar.str_orastiei_cs_residual_waste").state != "unavailable"
    assert (
        "Str. Orastiei (CS): could not reach e-primariaclujnapoca.ro (no answer within "
        "30 seconds). Using the schedule saved before the restart until the site "
        "answers; next try in 30 minutes"
    ) in _messages(caplog, logging.WARNING)

    site.exc = None
    await _tick(hass, freezer, RETRY_INTERVAL + timedelta(seconds=1))
    assert (
        "Str. Orastiei (CS): e-primariaclujnapoca.ro answers again; the schedule is up to date"
        in _messages(caplog, logging.INFO)
    )


async def test_site_down_at_first_setup_says_why(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, caplog: pytest.LogCaptureFixture
) -> None:
    site.exc = TimeoutError()
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert "could not reach e-primariaclujnapoca.ro (no answer within 30 seconds)" in caplog.text


async def test_fallback_to_only_row_warns_once(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await add_entry("Str. Orastiei", "CS", 1)
    site.rows = [row(street="Str. Orastiei", residual="Sambata")]
    await _tick(hass, freezer, DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    await _tick(hass, freezer, DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    warnings = [m for m in _messages(caplog, logging.WARNING) if "#2" in m]
    assert warnings == [
        "Str. Orastiei (CS): you picked schedule #2 for this street, but the site now "
        "lists only one; using that one"
    ]


async def test_unknown_day_format_message(
    hass: HomeAssistant, aioclient_mock, add_entry: AddEntry, caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeSite([row(street="Str. Test", glass="La cerere")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    await add_entry("Str. Test", "CS", 0)
    [warning] = [m for m in _messages(caplog, logging.WARNING) if "La cerere" in m]
    assert warning == (
        "Str. Test: cannot understand the glass collection days 'La cerere' "
        "(Unknown weekday 'la' in 'La cerere'), so the glass calendar is empty. The site "
        f"probably uses a new format; please report this line at {ISSUES_URL}"
    )


async def test_debug_log_per_check(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    await add_entry("Str. Orastiei", "CS", 0)
    assert any(
        m.startswith("Str. Orastiei (CS): fetched ScheduleRow(client_type='CS'")
        and m.endswith("next check in 24 hours")
        for m in _messages(caplog, logging.DEBUG)
    )


async def test_schedule_change_is_logged(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await add_entry("Str. Orastiei", "CS", 0)
    site.rows = [row(street="Str. Orastiei", residual="Luni")]
    await _tick(hass, freezer, DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    # Only the fields that changed are listed.
    assert (
        "Str. Orastiei (CS): the schedule changed on e-primariaclujnapoca.ro:\n"
        "Residual waste: Joi → Luni"
    ) in _messages(caplog, logging.INFO)


async def test_option_change_is_logged(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, caplog: pytest.LogCaptureFixture
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UPDATE_INTERVAL: 6}
    )
    await hass.async_block_till_done()
    assert (
        "Str. Orastiei (CS): checking e-primariaclujnapoca.ro every 6 hours from now on"
        in _messages(caplog, logging.INFO)
    )


# --- setup messages ---------------------------------------------------------------------


async def _search(hass: HomeAssistant, query: str) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"street": query})


async def test_setup_cannot_connect_is_logged(
    hass: HomeAssistant, site: FakeSite, caplog: pytest.LogCaptureFixture
) -> None:
    site.exc = TimeoutError()
    await _search(hass, "Orastiei")
    assert (
        "Setup: searching for 'Orastiei' failed: could not reach "
        "e-primariaclujnapoca.ro (no answer within 30 seconds)"
    ) in _messages(caplog, logging.WARNING)


async def test_setup_unexpected_page_is_logged(
    hass: HomeAssistant, site: FakeSite, caplog: pytest.LogCaptureFixture
) -> None:
    site.body = "<html>Mentenanta</html>"
    await _search(hass, "Orastiei")
    [error] = [m for m in _messages(caplog, logging.ERROR) if m.startswith("Setup:")]
    assert "Setup: searching for 'Orastiei' failed: the site's answer has no results table" in error
    assert "'<html>Mentenanta</html>'" in error


async def test_setup_second_lookup_failure_is_logged(
    hass: HomeAssistant, site: FakeSite, caplog: pytest.LogCaptureFixture
) -> None:
    result = await _search(hass, "Orastiei")
    site.fail_after = len(site.queries)
    await hass.config_entries.flow.async_configure(result["flow_id"], {"row": "0"})
    assert any(
        m.startswith("Setup: looking up Str. Orastiei (CS) again failed: could not reach")
        for m in _messages(caplog, logging.WARNING)
    )


async def test_setup_debug_logs_match_count(
    hass: HomeAssistant, site: FakeSite, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    await _search(hass, "Orastiei")
    assert "Setup: 'Orastiei' matched 3 rows" in _messages(caplog, logging.DEBUG)
