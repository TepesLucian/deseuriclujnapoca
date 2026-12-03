"""Setup, unload and refresh (coordinator) tests."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from custom_components.deseuri_cluj.api import SEARCH_URL
from custom_components.deseuri_cluj.const import DEFAULT_UPDATE_INTERVAL

from .conftest import FakeSite, row

AddEntry = Callable[..., Awaitable[MockConfigEntry]]
RESIDUAL = "calendar.str_orastiei_cs_residual_waste"


async def _refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_setup_and_unload(hass: HomeAssistant, site: FakeSite, add_entry: AddEntry) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 1)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.data.residual_days == "Vineri"
    assert len(hass.states.async_entity_ids("calendar")) == 4

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert all(
        hass.states.get(e).state == STATE_UNAVAILABLE
        for e in hass.states.async_entity_ids("calendar")
    )


async def test_setup_uses_prefix_fallback(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    await add_entry("Str. Orastiei", "CS", 0)
    assert site.queries == ["str. orastiei", "orastiei"]


async def test_site_down_at_startup_retries(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    site.exc = TimeoutError()
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_street_missing_at_startup_retries(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Disparuta", "CS", 0)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unexpected_page_at_startup_retries(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry
) -> None:
    site.body = "<html>Mentenanta</html>"
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_refresh_picks_up_schedule_changes(
    hass: HomeAssistant,
    aioclient_mock,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    fake = FakeSite([row(street="Str. Orastiei", residual="Joi")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert entry.runtime_data.data.residual_days == "Joi"

    fake.rows = [row(street="Str. Orastiei", residual="Luni")]
    await _refresh(hass, freezer)
    assert entry.runtime_data.data.residual_days == "Luni"


async def test_refresh_failure_keeps_last_known_schedule(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 0)
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE

    site.exc = TimeoutError()
    await _refresh(hass, freezer)
    # The calendars keep working with the schedule they had.
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE
    assert entry.runtime_data.data.residual_days == "Joi"
    assert not entry.runtime_data.last_update_success

    site.exc = None
    await _refresh(hass, freezer)
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE
    assert entry.runtime_data.last_update_success


async def test_street_removed_from_site(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog,
) -> None:
    await add_entry("Str. Orastiei", "CS", 0)
    site.rows = []
    await _refresh(hass, freezer)
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE
    assert "Str. Orastiei (CS) is no longer listed on https://e-primariaclujnapoca.ro/deseuri/" in caplog.text
    assert "delete this entry and add the street again" in caplog.text


async def test_variant_falls_back_when_only_one_row_left(
    hass: HomeAssistant,
    site: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    entry = await add_entry("Str. Orastiei", "CS", 1)
    site.rows = [row(street="Str. Orastiei", residual="Sambata")]
    await _refresh(hass, freezer)
    assert entry.runtime_data.data.residual_days == "Sambata"
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE


async def test_variant_gone(
    hass: HomeAssistant,
    aioclient_mock,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    caplog,
) -> None:
    fake = FakeSite([row(street="Str. Orastiei", residual=d) for d in ("Joi", "Luni", "Marti")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    entry = await add_entry("Str. Orastiei", "CS", 2)
    assert entry.runtime_data.data.residual_days == "Marti"

    fake.rows = fake.rows[:2]
    await _refresh(hass, freezer)
    assert hass.states.get(RESIDUAL).state != STATE_UNAVAILABLE
    assert entry.runtime_data.data.residual_days == "Marti"
    assert "now has 2 schedules on the site and the one you picked (#3) is gone" in caplog.text


async def test_entry_without_variant_uses_first_row(
    hass: HomeAssistant, site: FakeSite
) -> None:
    entry = MockConfigEntry(
        domain="deseuri_cluj",
        title="Str. Orastiei",
        unique_id="CS|Str. Orastiei|0",
        data={"street": "Str. Orastiei", "client_type": "CS"},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.data.residual_days == "Joi"
