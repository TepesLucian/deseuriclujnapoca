"""The Deșeuri Cluj-Napoca integration."""

from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DeseuriClient
from .const import update_interval
from .coordinator import DeseuriConfigEntry, DeseuriCoordinator, schedule_store

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.EVENT]


async def async_setup_entry(hass: HomeAssistant, entry: DeseuriConfigEntry) -> bool:
    """Set up a street from a config entry."""
    coordinator = DeseuriCoordinator(
        hass, entry, DeseuriClient(async_get_clientsession(hass))
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: DeseuriConfigEntry) -> None:
    """Apply a new fetch interval without reloading."""
    coordinator = entry.runtime_data
    new_interval = update_interval(entry.options)
    if coordinator.update_interval == new_interval:
        return
    coordinator.update_interval = new_interval
    _LOGGER.info(
        "%s: checking e-primariaclujnapoca.ro every %d hours from now on",
        entry.title,
        new_interval.total_seconds() // 3600,
    )
    # Fetch now; the next fetch is then scheduled with the new interval.
    await coordinator.async_refresh()


async def async_unload_entry(hass: HomeAssistant, entry: DeseuriConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: DeseuriConfigEntry) -> None:
    """Forget the saved schedule when a street is removed."""
    await schedule_store(hass, entry.entry_id).async_remove()
