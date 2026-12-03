"""Event entity that fires when a street's schedule changes."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .changes import ScheduleChange
from .const import EVENT_TYPE_SCHEDULE_CHANGED, lang
from .coordinator import DeseuriConfigEntry, DeseuriCoordinator
from .entity import DeseuriEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DeseuriConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the schedule change event entity."""
    async_add_entities([ScheduleChangeEvent(entry.runtime_data)])


class ScheduleChangeEvent(DeseuriEntity, EventEntity):
    """Fires "schedule_changed" when the city changes this street's schedule."""

    _attr_translation_key = "schedule_change"
    _attr_event_types = [EVENT_TYPE_SCHEDULE_CHANGED]

    def __init__(self, coordinator: DeseuriCoordinator) -> None:
        super().__init__(coordinator, "schedule_change")
        self._handled: ScheduleChange | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # A change found by the first refresh after a restart happens before this
        # entity exists; fire it now.
        self._fire_if_new()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._fire_if_new()
        super()._handle_coordinator_update()

    @callback
    def _fire_if_new(self) -> None:
        change = self.coordinator.last_change
        if change is None or change is self._handled:
            return
        self._handled = change
        self._trigger_event(
            EVENT_TYPE_SCHEDULE_CHANGED,
            change.as_event_data(lang(self.hass.config.language)),
        )
        self.async_write_ha_state()
