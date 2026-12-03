"""Shared entity base."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SITE_URL
from .coordinator import DeseuriCoordinator

SOURCE_URL = SITE_URL


def device_info(entry: ConfigEntry) -> DeviceInfo:
    """One device per street; all of its entities belong to it."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
        name=entry.title,
        manufacturer="Primăria Cluj-Napoca",
        model="Program colectare deșeuri",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url=SOURCE_URL,
    )


class DeseuriEntity(CoordinatorEntity[DeseuriCoordinator]):
    """An entity of one street."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DeseuriCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}|{key}"
        self._attr_device_info = device_info(entry)

    @property
    def available(self) -> bool:
        """Available whenever a schedule is known.

        If a check fails, the last known schedule is still almost certainly
        right, so the calendars keep working (and reminders keep firing). The
        problem is logged instead.
        """
        return self.coordinator.data is not None
