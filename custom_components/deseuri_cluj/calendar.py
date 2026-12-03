"""Calendars with the collection days, one per waste stream."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import ScheduleRow
from .const import EVENT_TITLES, ISSUES_URL, TIME_ZONE, Stream, lang
from .coordinator import DeseuriConfigEntry, DeseuriCoordinator
from .entity import SOURCE_URL, DeseuriEntity
from .schedule import DayRule, parse_days, parse_shift

_LOGGER = logging.getLogger(__name__)

# Never generate more than this many days in one request.
MAX_RANGE = timedelta(days=750)
# How far ahead to look for the next collection (glass can be two weeks apart).
LOOKAHEAD = timedelta(days=45)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DeseuriConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one calendar per waste stream."""
    coordinator = entry.runtime_data
    async_add_entities(DeseuriCalendar(coordinator, stream) for stream in Stream)


def _days_and_shift(row: ScheduleRow, stream: Stream) -> tuple[str, str]:
    return {
        Stream.RESIDUAL: (row.residual_days, row.residual_shift),
        Stream.PAPER: (row.paper_days, row.recycling_shift),
        Stream.PLASTIC: (row.plastic_days, row.recycling_shift),
        Stream.GLASS: (row.glass_days, row.recycling_shift),
    }[stream]


class DeseuriCalendar(DeseuriEntity, CalendarEntity):
    """Collection days for one waste stream on one street."""

    def __init__(self, coordinator: DeseuriCoordinator, stream: Stream) -> None:
        super().__init__(coordinator, stream.value)
        self._stream = stream
        self._warned_about: str | None = None
        self._attr_translation_key = stream.value

    @property
    def event(self) -> CalendarEvent | None:
        """The current or next collection."""
        now = dt_util.now()
        for event in self._events(now - timedelta(days=1), now + LOOKAHEAD):
            if event.end_datetime_local > now:
                return event
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Collections overlapping [start_date, end_date)."""
        if end_date - start_date > MAX_RANGE:
            end_date = start_date + MAX_RANGE
        return [
            event
            for event in self._events(start_date, end_date)
            if event.end_datetime_local > start_date
            and event.start_datetime_local < end_date
        ]

    def _parse_days(self, raw_days: str, street: str) -> DayRule | None:
        try:
            return parse_days(raw_days)
        except ValueError as err:
            if self._warned_about != raw_days:
                self._warned_about = raw_days
                _LOGGER.warning(
                    "%s: cannot understand the %s collection days %r (%s), so the "
                    "%s calendar is empty. The site probably uses a new format; "
                    "please report this line at %s",
                    street,
                    self._stream.value,
                    raw_days,
                    err,
                    self._stream.value,
                    ISSUES_URL,
                )
            return None

    def _events(self, start: datetime, end: datetime) -> list[CalendarEvent]:
        row = self.coordinator.data
        if row is None:
            return []
        raw_days, raw_shift = _days_and_shift(row, self._stream)
        rule = self._parse_days(raw_days, row.street)
        if rule is None:
            return []
        shift = parse_shift(raw_shift)

        tz = dt_util.get_time_zone(TIME_ZONE)
        title = EVENT_TITLES[lang(self.hass.config.language)][self._stream]
        description = f"{raw_days}"
        if shift.number is not None or shift.has_window:
            description += f"\nSchimb / interval: {raw_shift}"
        description += f"\n{SOURCE_URL}"

        # Start a day early so an overnight window that began yesterday is included.
        first_day = start.astimezone(tz).date() - timedelta(days=1)
        last_day = end.astimezone(tz).date() + timedelta(days=1)

        events: list[CalendarEvent] = []
        for day in rule.dates(first_day, last_day):
            event_start: date | datetime
            event_end: date | datetime
            if shift.has_window:
                event_start = datetime.combine(day, shift.start, tz)  # type: ignore[arg-type]
                end_day = day + timedelta(days=1) if shift.overnight else day
                event_end = datetime.combine(end_day, shift.end, tz)  # type: ignore[arg-type]
            else:
                event_start, event_end = day, day + timedelta(days=1)
            events.append(
                CalendarEvent(
                    start=event_start,
                    end=event_end,
                    summary=title,
                    description=description,
                    location=row.street,
                    uid=f"{self.unique_id}|{day.isoformat()}",
                )
            )
        return events
