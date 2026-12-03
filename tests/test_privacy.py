"""The street name goes to e-primariaclujnapoca.ro and nowhere else.

These tests back the README's Privacy section. If one fails, fix the code or
update the README before releasing.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
from pathlib import Path
import re
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)
from yarl import URL

from homeassistant import config_entries
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.deseuri_cluj.api import (
    SEARCH_URL,
    DeseuriClient,
    DeseuriConnectionError,
)
from custom_components.deseuri_cluj.const import (
    CONF_UPDATE_INTERVAL,
    ISSUES_URL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    EVENT_SCHEDULE_CHANGED,
)

from .conftest import FakeSite, row

INTEGRATION = Path(__file__).parents[1] / "custom_components" / DOMAIN
SITE_HOST = "e-primariaclujnapoca.ro"
AddEntry = Callable[..., Awaitable[MockConfigEntry]]


# --- static checks on the source ----------------------------------------------------


def _sources() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in INTEGRATION.glob("*.py")}


def test_only_one_url_is_requested() -> None:
    """Every URL in the code is on the city's site, except the issue tracker link,
    which only appears in log messages (see test_only_the_client_makes_requests)."""
    for name, source in _sources().items():
        for url in re.findall(r"https?://[^\s\"'<>)]+", source):
            assert URL(url).host == SITE_HOST or url == ISSUES_URL, f"{name}: {url}"
    assert URL(SEARCH_URL).scheme == "https"
    assert URL(SEARCH_URL).host == SITE_HOST


def test_only_the_client_makes_requests() -> None:
    """Only api.py sends HTTP requests, and only to SEARCH_URL."""
    request_call = re.compile(
        r"session\.(get|post|put|patch|delete|head|request|ws_connect)\(\s*([^,)\s]+)"
    )
    for name, source in _sources().items():
        calls = request_call.findall(source)
        if name == "api.py":
            assert calls == [("post", "SEARCH_URL")]
        else:
            assert calls == [], name


def test_no_other_network_libraries() -> None:
    forbidden = re.compile(
        r"^\s*(import|from)\s+(socket|urllib|http\.client|requests|httpx|smtplib|ftplib)\b",
        re.M,
    )
    for name, source in _sources().items():
        assert not forbidden.search(source), name


def test_no_extra_requirements() -> None:
    import json

    manifest = json.loads((INTEGRATION / "manifest.json").read_text())
    assert manifest["requirements"] == []
    assert "dependencies" not in manifest or manifest["dependencies"] == []


# --- what is actually sent ----------------------------------------------------------


@pytest.fixture
async def private_home(hass: HomeAssistant) -> dict[str, str]:
    """Home details that must never appear in a request."""
    await hass.config.async_update(
        location_name="Casa Popescu",
        latitude=46.7712345,
        longitude=23.6234567,
        elevation=360,
    )
    return {
        "name": "Casa Popescu",
        "lat": "46.7712345",
        "lon": "23.6234567",
        "house": "Nr. 17",
    }


async def test_every_request_goes_to_the_site_with_only_the_street(
    hass: HomeAssistant,
    site: FakeSite,
    aioclient_mock,
    private_home: dict[str, str],
    freezer: FrozenDateTimeFactory,
) -> None:
    # Set up through the UI, change the interval, let it refresh, reload it.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"street": "Str. Orăștiei"}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"row": "2"})
    await hass.async_block_till_done()
    entry = result["result"]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UPDATE_INTERVAL: 1}
    )
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=1, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    calls = aioclient_mock.mock_calls
    assert len(calls) >= 6
    for method, url, data, _headers in calls:
        assert method.lower() == "post"
        assert str(url) == SEARCH_URL
        assert set(data) == {"searchq", "campuri"}
        assert data["campuri"] == "0"
        assert data["searchq"] in {"str. orastiei", "orastiei"}
        sent = repr(data)
        for secret in private_home.values():
            assert secret.lower() not in sent.lower()


async def test_saved_entry_holds_only_the_street(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert set(entry.data) == {"street", "client_type", "variant"}


# --- redirects ------------------------------------------------------------------------


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308, 204, 404, 500])
async def test_non_200_is_an_error(
    hass: HomeAssistant, aioclient_mock, status: int
) -> None:
    aioclient_mock.post(
        SEARCH_URL, status=status, headers={"Location": "https://elsewhere.example/"}
    )
    client = DeseuriClient(async_get_clientsession(hass))
    with pytest.raises(DeseuriConnectionError):
        await client.search("orastiei")


class _RecordingSession:
    """Stands in for aiohttp.ClientSession and records how it is called."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def post(self, *args: Any, **kwargs: Any) -> Any:
        self.calls.append(("post", args, kwargs))

        class _Response:
            status = 200

            async def __aenter__(self) -> _Response:
                return self

            async def __aexit__(self, *exc: Any) -> None:
                return None

            async def text(self, **_: Any) -> str:
                return "<table></table>"

        return _Response()


async def test_redirects_are_not_followed() -> None:
    session = _RecordingSession()
    await DeseuriClient(session).search("orastiei")  # type: ignore[arg-type]
    [(method, args, kwargs)] = session.calls
    assert method == "post"
    assert args == (SEARCH_URL,)
    assert kwargs["allow_redirects"] is False
    assert kwargs["data"] == {"searchq": "orastiei", "campuri": "0"}
    assert set(kwargs) == {"data", "timeout", "allow_redirects"}


# --- change announcements see the new schedule ---------------------------------------


async def test_change_is_announced_after_calendars_update(
    hass: HomeAssistant,
    aioclient_mock,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    fake = FakeSite([row(street="Str. Test", glass="Vineri")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    entry = await add_entry("Str. Test", "CS", 0)

    seen_by_listener: list[str] = []

    @callback
    def _listener(event: Event) -> None:
        # Runs the moment the event fires.
        seen_by_listener.append(entry.runtime_data.data.glass_days)

    hass.bus.async_listen(EVENT_SCHEDULE_CHANGED, _listener)
    events = async_capture_events(hass, EVENT_SCHEDULE_CHANGED)

    fake.rows = [row(street="Str. Test", glass="Joi 2-4")]
    freezer.tick(DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert len(events) == 1
    assert seen_by_listener == ["Joi 2-4"]
