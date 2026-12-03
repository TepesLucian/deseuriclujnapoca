"""The fetch interval option."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.deseuri_cluj.const import (
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    update_interval,
)

from .conftest import FakeSite

AddEntry = Callable[..., Awaitable[MockConfigEntry]]


async def _set_hours(hass: HomeAssistant, entry: MockConfigEntry, hours: Any) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UPDATE_INTERVAL: hours}
    )
    await hass.async_block_till_done()
    return result


async def _advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


# --- update_interval() --------------------------------------------------------------


@pytest.mark.parametrize(
    ("options", "hours"),
    [
        ({}, 24),
        ({CONF_UPDATE_INTERVAL: 6}, 6),
        ({CONF_UPDATE_INTERVAL: 6.0}, 6),
        ({CONF_UPDATE_INTERVAL: "12"}, 12),
        ({CONF_UPDATE_INTERVAL: 0}, 1),
        ({CONF_UPDATE_INTERVAL: -5}, 1),
        ({CONF_UPDATE_INTERVAL: 1000}, 168),
        ({CONF_UPDATE_INTERVAL: None}, 24),
        ({CONF_UPDATE_INTERVAL: "often"}, 24),
    ],
)
def test_update_interval(options: dict[str, Any], hours: int) -> None:
    assert update_interval(options) == timedelta(hours=hours)


def test_default_is_one_day() -> None:
    assert DEFAULT_UPDATE_INTERVAL == timedelta(days=1)


# --- the coordinator uses it -----------------------------------------------------------


async def test_default_fetches_once_a_day(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, freezer: FrozenDateTimeFactory
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert entry.runtime_data.update_interval == timedelta(days=1)
    fetches = len(site.queries)

    await _advance(hass, freezer, timedelta(hours=23))
    assert len(site.queries) == fetches
    await _advance(hass, freezer, timedelta(hours=1, seconds=1))
    assert len(site.queries) > fetches


async def test_saved_option_is_used_at_startup(
    hass: HomeAssistant, site: FakeSite, freezer: FrozenDateTimeFactory
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Str. Orastiei (CS)",
        unique_id="CS|Str. Orastiei|0",
        data={"street": "Str. Orastiei", "client_type": "CS", "variant": 0},
        options={CONF_UPDATE_INTERVAL: 3},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval == timedelta(hours=3)

    fetches = len(site.queries)
    await _advance(hass, freezer, timedelta(hours=3, seconds=1))
    assert len(site.queries) > fetches


# --- the options flow -----------------------------------------------------------------


async def test_options_form_shows_current_value(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    [key] = result["data_schema"].schema
    assert key == CONF_UPDATE_INTERVAL
    assert key.default() == 24
    selector = result["data_schema"].schema[key]
    assert selector.config["min"] == 1
    assert selector.config["max"] == 168
    assert selector.config["unit_of_measurement"] == "h"


async def test_change_interval_applies_without_reload(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, freezer: FrozenDateTimeFactory
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    coordinator = entry.runtime_data

    result = await _set_hours(hass, entry, 6.0)  # the number selector sends floats
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_UPDATE_INTERVAL: 6}
    # Same coordinator: the entry was not reloaded.
    assert entry.runtime_data is coordinator
    assert coordinator.update_interval == timedelta(hours=6)

    # It fetched right away and now fetches every 6 hours.
    fetches = len(site.queries)
    await _advance(hass, freezer, timedelta(hours=5))
    assert len(site.queries) == fetches
    await _advance(hass, freezer, timedelta(hours=1, seconds=1))
    assert len(site.queries) > fetches

    # The form now shows the new value.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    [key] = result["data_schema"].schema
    assert key.default() == 6


async def test_change_interval_fetches_immediately(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    fetches = len(site.queries)
    await _set_hours(hass, entry, 2)
    assert len(site.queries) > fetches


async def test_same_interval_does_nothing(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    fetches = len(site.queries)
    await _set_hours(hass, entry, 24)
    assert entry.options == {CONF_UPDATE_INTERVAL: 24}
    assert len(site.queries) == fetches


@pytest.mark.parametrize("hours", [0, 169, -1])
async def test_out_of_range_is_rejected(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, hours: int
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    with pytest.raises(vol.Invalid):
        await _set_hours(hass, entry, hours)
    assert entry.options == {}


async def test_option_survives_reload(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    await _set_hours(hass, entry, 48)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval == timedelta(hours=48)
