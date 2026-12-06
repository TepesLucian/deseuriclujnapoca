"""The diagnostics download."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
import json
from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.core import HomeAssistant

from custom_components.deseuri_cluj.api import SEARCH_URL
from custom_components.deseuri_cluj.const import DEFAULT_UPDATE_INTERVAL
from custom_components.deseuri_cluj.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSite, row

AddEntry = Callable[..., Awaitable[MockConfigEntry]]

MANIFEST = Path(__file__).parents[1] / "custom_components" / "deseuri_cluj" / "manifest.json"


async def test_diagnostics(
    hass: HomeAssistant,
    aioclient_mock,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    fake = FakeSite(
        [
            row(
                street="Str. Test",
                residual="Ma-J-S",
                residual_shift="3 / 22:00 - 06:00",
                paper="",
                glass="Miercuri 1-3",
                plastic="La cerere",
                recycling_shift="1 /",
            )
        ]
    )
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    entry = await add_entry("Str. Test", "CS", 0)

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["integration_version"] == json.loads(MANIFEST.read_text())["version"]
    assert diag["entry"] == {
        "title": "Str. Test (CS)",
        "data": {"street": "Str. Test", "client_type": "CS", "variant": 0},
        "options": {},
    }
    assert diag["status"]["last_check_ok"] is True
    assert diag["status"]["last_successful_check"] is not None
    assert diag["status"]["last_error"] is None
    assert diag["status"]["using_last_known_schedule"] is False
    assert diag["status"]["next_check_in_minutes"] == 24 * 60
    assert diag["schedule"]["residual_days"] == "Ma-J-S"
    assert diag["saved_schedule"] == {"row": diag["schedule"]}
    assert diag["last_change"] is None
    assert diag["schedule_read_as"] == {
        "residual": {
            "days": "Ma-J-S",
            "shift": "3 / 22:00 - 06:00",
            "weekdays": ["Tue", "Thu", "Sat"],
            "hours": "22:00-06:00",
        },
        "paper": {"days": "", "shift": "1 /", "read_as": "no collection", "hours": "all day"},
        "plastic": {
            "days": "La cerere",
            "shift": "1 /",
            "error": "Unknown weekday 'la' in 'La cerere'",
            "hours": "all day",
        },
        "glass": {
            "days": "Miercuri 1-3",
            "shift": "1 /",
            "weekdays": ["Wed"],
            "weeks_of_month": [1, 3],
            "hours": "all day",
        },
    }

    # After a failure and a change, both show up.
    fake.exc = TimeoutError()
    freezer.tick(DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["status"]["last_check_ok"] is False
    assert diag["status"]["last_error"].startswith("could not reach e-primariaclujnapoca.ro")
    assert diag["status"]["using_last_known_schedule"] is True
    assert diag["status"]["next_check_in_minutes"] == 30

    fake.exc = None
    fake.rows = [row(street="Str. Test", residual="Luni")]
    freezer.tick(timedelta(minutes=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["status"]["last_check_ok"] is True
    assert diag["last_change"]["changes"]["residual_days"] == {"old": "Ma-J-S", "new": "Luni"}


async def test_diagnostics_via_http(
    hass: HomeAssistant, site: FakeSite, add_entry: AddEntry, hass_client
) -> None:
    """The download button works (uses Home Assistant's diagnostics endpoint)."""
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "diagnostics", {})
    entry = await add_entry("Str. Orastiei", "CS", 0)
    client = await hass_client()
    resp = await client.get(f"/api/diagnostics/config_entry/{entry.entry_id}")
    assert resp.status == 200
    body = await resp.json()
    assert body["data"]["schedule"]["street"] == "Str. Orastiei"
