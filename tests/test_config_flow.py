"""Tests for the config flow (type a street, pick a row)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import aiohttp
import pytest

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.deseuri_cluj.api import SEARCH_URL
from custom_components.deseuri_cluj.const import DOMAIN

from .conftest import FakeSite, row



async def _start(hass: HomeAssistant) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}
    return result


async def _search(hass: HomeAssistant, query: str) -> dict[str, Any]:
    result = await _start(hass)
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"street": query}
    )


async def _pick(hass: HomeAssistant, result: dict[str, Any], index: int) -> dict[str, Any]:
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pick"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"row": str(index)}
    )
    await hass.async_block_till_done()
    return result


def _options(result: dict[str, Any]) -> list[dict[str, str]]:
    schema = result["data_schema"].schema
    [selector] = schema.values()
    return selector.config["options"]


async def test_pick_step_lists_all_matching_rows(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _search(hass, "Orăștiei")
    assert result["step_id"] == "pick"
    assert result["description_placeholders"] == {"count": "3"}
    options = _options(result)
    assert [o["value"] for o in options] == ["0", "1", "2"]
    assert options[0]["label"] == (
        "Str. Orastiei — houses — residual Joi · paper Vineri · "
        "plastic Luni · glass Miercuri 1-3"
    )
    assert "apartment blocks" in options[1]["label"]
    assert "residual Vineri" in options[2]["label"]


async def test_create_entry_second_house_variant(
    hass: HomeAssistant, site: FakeSite, bucharest: None
) -> None:
    result = await _pick(hass, await _search(hass, "Orastiei"), 2)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Str. Orastiei (houses) #2"
    assert result["data"] == {"street": "Str. Orastiei", "client_type": "CS", "variant": 1}
    assert result["result"].unique_id == "CS|Str. Orastiei|1"

    entry = result["result"]
    assert entry.state is ConfigEntryState.LOADED
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert sorted(e.entity_id for e in entities) == [
        "calendar.str_orastiei_houses_2_glass",
        "calendar.str_orastiei_houses_2_paper_and_cardboard",
        "calendar.str_orastiei_houses_2_plastic_and_metal",
        "calendar.str_orastiei_houses_2_residual_waste",
        "event.str_orastiei_houses_2_schedule_change",
    ]
    # The second house row is collected on Fridays, not Thursdays.
    state = hass.states.get("calendar.str_orastiei_houses_2_residual_waste")
    assert state.attributes["message"] == "Residual waste"
    assert datetime.fromisoformat(state.attributes["start_time"]).weekday() == 4


async def test_create_entry_first_house_variant(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _pick(hass, await _search(hass, "Orastiei"), 0)
    assert result["title"] == "Str. Orastiei (houses) #1"
    assert result["data"]["variant"] == 0


async def test_unique_row_has_no_number(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _pick(hass, await _search(hass, "Orastiei"), 1)
    assert result["title"] == "Str. Orastiei (apartment blocks)"
    assert result["data"] == {"street": "Str. Orastiei", "client_type": "AP", "variant": 0}


async def test_single_result_skips_pick(hass: HomeAssistant, aioclient_mock) -> None:
    fake = FakeSite([row(street="Str. Unica")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    result = await _search(hass, "unica")
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Str. Unica (houses)"


async def test_query_is_sent_without_diacritics(hass: HomeAssistant, site: FakeSite) -> None:
    await _search(hass, "  Orăștiei  ")
    assert site.queries[0] == "orastiei"


async def test_device_is_created(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _pick(hass, await _search(hass, "Orastiei"), 1)
    device = dr.async_get(hass).async_get_device(
        identifiers={(DOMAIN, result["result"].unique_id)}
    )
    assert device is not None
    assert device.name == "Str. Orastiei (apartment blocks)"
    assert device.entry_type is dr.DeviceEntryType.SERVICE
    assert device.configuration_url == "https://e-primariaclujnapoca.ro/deseuri/"


@pytest.mark.parametrize("query", ["", "ab", " a ", "ăș"])
async def test_query_too_short(hass: HomeAssistant, site: FakeSite, query: str) -> None:
    result = await _search(hass, query)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"street": "query_too_short"}
    assert site.queries == []


async def test_no_results(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _search(hass, "Inexistenta")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"street": "no_results"}


async def test_too_many_results(hass: HomeAssistant, aioclient_mock) -> None:
    fake = FakeSite([row(street=f"Str. Strada {i}") for i in range(600)])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    result = await _search(hass, "strada")
    assert result["errors"] == {"street": "too_many_results"}


@pytest.mark.parametrize(
    "exc", [aiohttp.ClientConnectionError(), TimeoutError()]
)
async def test_cannot_connect(hass: HomeAssistant, site: FakeSite, exc: Exception) -> None:
    site.exc = exc
    result = await _search(hass, "Orastiei")
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_http_error(hass: HomeAssistant, site: FakeSite) -> None:
    site.status = 500
    result = await _search(hass, "Orastiei")
    assert result["errors"] == {"base": "cannot_connect"}


async def test_unexpected_page(hass: HomeAssistant, site: FakeSite) -> None:
    site.body = "<html>Mentenanta</html>"
    result = await _search(hass, "Orastiei")
    assert result["errors"] == {"base": "unknown"}


async def test_recovers_after_error(hass: HomeAssistant, site: FakeSite) -> None:
    site.exc = TimeoutError()
    result = await _search(hass, "Orastiei")
    assert result["errors"] == {"base": "cannot_connect"}
    # The form keeps what was typed.
    [key] = result["data_schema"].schema
    assert key.default() == "Orastiei"

    site.exc = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"street": "Orastiei"}
    )
    assert result["step_id"] == "pick"


async def test_site_fails_while_creating(hass: HomeAssistant, site: FakeSite) -> None:
    result = await _search(hass, "Orastiei")
    site.fail_after = len(site.queries)
    result = await _pick(hass, result, 2)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_already_configured(hass: HomeAssistant, site: FakeSite) -> None:
    await _pick(hass, await _search(hass, "Orastiei"), 2)
    result = await _pick(hass, await _search(hass, "Orastiei"), 2)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_other_variant_is_not_a_duplicate(hass: HomeAssistant, site: FakeSite) -> None:
    await _pick(hass, await _search(hass, "Orastiei"), 2)
    result = await _pick(hass, await _search(hass, "Orastiei"), 0)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2


async def test_romanian_labels(hass: HomeAssistant, site: FakeSite) -> None:
    hass.config.language = "ro"
    result = await _search(hass, "Orastiei")
    assert _options(result)[0]["label"] == (
        "Str. Orastiei — case — rezidual Joi · carton Vineri · "
        "plastic Luni · sticlă Miercuri 1-3"
    )
    result = await _pick(hass, result, 1)
    assert result["title"] == "Str. Orastiei (blocuri)"


async def test_hungarian_labels(hass: HomeAssistant, site: FakeSite) -> None:
    hass.config.language = "hu"
    result = await _search(hass, "Orastiei")
    assert _options(result)[0]["label"] == (
        "Str. Orastiei — házak — vegyes Joi · papír Vineri · "
        "műanyag Luni · üveg Miercuri 1-3"
    )
    result = await _pick(hass, result, 1)
    assert result["title"] == "Str. Orastiei (tömbházak)"


@pytest.mark.parametrize("query", ["Str. Orastiei", "Str. Orăștiei", "str orastiei"])
async def test_query_with_prefix(hass: HomeAssistant, site: FakeSite, query: str) -> None:
    """The site ignores prefixes, so "Str. Orastiei" is retried as "Orastiei"."""
    result = await _search(hass, query)
    assert result["step_id"] == "pick"
    assert result["description_placeholders"] == {"count": "3"}
    assert site.queries[:2] == [query.lower().replace("ă", "a").replace("ș", "s"), "orastiei"]
