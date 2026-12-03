"""Diagnostics download (Settings → Devices & services → ⋮ → Download diagnostics)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .api import ScheduleRow
from .const import DOMAIN, lang
from .coordinator import DeseuriConfigEntry, schedule_store
from .schedule import parse_days, parse_shift

_FIELDS = {
    "residual": ("residual_days", "residual_shift"),
    "paper": ("paper_days", "recycling_shift"),
    "plastic": ("plastic_days", "recycling_shift"),
    "glass": ("glass_days", "recycling_shift"),
}
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _how_read(row: ScheduleRow) -> dict[str, Any]:
    """How each stream's site text is understood: helps spot parsing problems."""
    out: dict[str, Any] = {}
    for stream, (days_field, shift_field) in _FIELDS.items():
        days_text, shift_text = getattr(row, days_field), getattr(row, shift_field)
        item: dict[str, Any] = {"days": days_text, "shift": shift_text}
        try:
            rule = parse_days(days_text)
        except ValueError as err:
            item["error"] = str(err)
        else:
            if rule is None:
                item["read_as"] = "no collection"
            else:
                item["weekdays"] = [_WEEKDAYS[d] for d in sorted(rule.weekdays)]
                if rule.occurrences:
                    item["weeks_of_month"] = sorted(rule.occurrences)
        shift = parse_shift(shift_text)
        item["hours"] = (
            f"{shift.start:%H:%M}-{shift.end:%H:%M}" if shift.has_window else "all day"
        )
        out[stream] = item
    return out


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DeseuriConfigEntry
) -> dict[str, Any]:
    """Everything needed to understand a problem. Contains the street name."""
    coordinator = entry.runtime_data
    integration = await async_get_integration(hass, DOMAIN)
    saved = await schedule_store(hass, entry.entry_id).async_load()
    row = coordinator.data
    change = coordinator.last_change
    success_time = coordinator.last_update_success_time

    return {
        "integration_version": str(integration.version),
        "entry": {
            "title": entry.title,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "status": {
            "last_check_ok": coordinator.last_update_success,
            "last_successful_check": success_time.isoformat() if success_time else None,
            "last_error": str(coordinator.last_exception)
            if coordinator.last_exception
            else None,
            "using_last_known_schedule": coordinator.degraded,
            "next_check_in_minutes": int(coordinator.update_interval.total_seconds() // 60)
            if coordinator.update_interval
            else None,
        },
        "schedule": asdict(row) if row else None,
        "schedule_read_as": _how_read(row) if row else None,
        "saved_schedule": saved,
        "last_change": change.as_event_data(lang(hass.config.language)) if change else None,
    }
