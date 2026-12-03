"""Data update coordinator for Deșeuri Cluj-Napoca."""

from __future__ import annotations

from dataclasses import asdict
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import (
    TimestampDataUpdateCoordinator,
    UpdateFailed,
)

from .api import DeseuriClient, DeseuriError, ScheduleRow
from .changes import ScheduleChange, compare
from .const import (
    CONF_CLIENT_TYPE,
    CONF_STREET,
    CONF_VARIANT,
    DOMAIN,
    EVENT_SCHEDULE_CHANGED,
    SITE_URL,
    lang,
    update_interval,
)

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
# After a failed check, try again this soon instead of waiting a whole interval.
RETRY_INTERVAL = timedelta(minutes=30)

type DeseuriConfigEntry = ConfigEntry[DeseuriCoordinator]


def schedule_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Where the last known schedule of an entry is kept between restarts."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


def _minutes(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    if minutes % 60 == 0:
        hours = minutes // 60
        return f"{hours} hour" if hours == 1 else f"{hours} hours"
    return f"{minutes} minutes"


class DeseuriCoordinator(TimestampDataUpdateCoordinator[ScheduleRow]):
    """Fetch the schedule row for one street and notice when it changes.

    When the site can't be reached, the last known schedule stays in use (city
    schedules rarely change) and the site is asked again after RETRY_INTERVAL.
    """

    config_entry: DeseuriConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: DeseuriConfigEntry, client: DeseuriClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            # Appears in Home Assistant's own messages, e.g.
            # "Error fetching Str. Orastiei (houses) schedule data: ...".
            name=f"{entry.title} schedule",
            update_interval=update_interval(entry.options),
        )
        self.client = client
        self._store = schedule_store(hass, entry.entry_id)
        self._known: ScheduleRow | None = None
        # The most recent change seen since Home Assistant started.
        self.last_change: ScheduleChange | None = None
        self._pending_change: ScheduleChange | None = None
        # True while running on a saved or last known schedule after a failure.
        self.degraded = False
        self._warned_fallback = False

    @property
    def configured_interval(self) -> timedelta:
        return update_interval(self.config_entry.options)

    async def _async_setup(self) -> None:
        """Load the schedule seen before the last restart."""
        stored = await self._store.async_load()
        if not stored:
            return
        try:
            self._known = ScheduleRow(**stored["row"])
        except (KeyError, TypeError) as err:
            _LOGGER.warning(
                "%s: ignoring the saved schedule in .storage/%s because it can't be "
                "read (%s: %s). It will be replaced at the next successful check; "
                "a schedule change made in the meantime won't be reported",
                self.config_entry.title,
                self._store.key,
                type(err).__name__,
                err,
            )

    async def _async_update_data(self) -> ScheduleRow:
        try:
            row = await self._fetch()
        except UpdateFailed as err:
            return self._handle_failure(err)

        if self.degraded:
            _LOGGER.info(
                "%s: e-primariaclujnapoca.ro answers again; the schedule is up to date",
                self.config_entry.title,
            )
            self.degraded = False
        self.update_interval = self.configured_interval
        _LOGGER.debug(
            "%s: fetched %s; next check in %s",
            self.config_entry.title,
            row,
            _minutes(self.update_interval),
        )

        if self._known != row:
            if self._known is not None and (change := compare(self._known, row)):
                # Announced once the new data is in place, see _async_refresh_finished.
                self._pending_change = change
            self._known = row
            await self._store.async_save({"row": asdict(row)})
        return row

    def _handle_failure(self, err: UpdateFailed) -> ScheduleRow:
        retry = min(RETRY_INTERVAL, self.configured_interval)
        self.update_interval = retry
        self.degraded = True

        if self.data is None and self._known is not None:
            # Home Assistant just started and the site is down: use the schedule
            # saved before the restart rather than showing nothing.
            _LOGGER.warning(
                "%s: %s. Using the schedule saved before the restart until the site "
                "answers; next try in %s",
                self.config_entry.title,
                err,
                _minutes(retry),
            )
            return self._known

        if self.data is None:
            # Nothing to show yet: Home Assistant retries the setup by itself.
            raise err

        # Home Assistant logs this once (as "Error fetching ... data: <message>")
        # and again when it recovers.
        raise UpdateFailed(
            f"{err}. The calendars keep showing the last known schedule; "
            f"next try in {_minutes(retry)}"
        ) from err

    @callback
    def _async_refresh_finished(self) -> None:
        """Runs after self.data is updated and before entities are told.

        Announcing here means automations triggered by the change already see
        the new schedule in the calendars.
        """
        super()._async_refresh_finished()
        if (change := self._pending_change) is not None:
            self._pending_change = None
            self._announce(change)

    def _announce(self, change: ScheduleChange) -> None:
        language = lang(self.hass.config.language)
        _LOGGER.info(
            "%s: the schedule changed on e-primariaclujnapoca.ro:\n%s",
            self.config_entry.title,
            change.summary(language),
        )
        self.last_change = change
        self.hass.bus.async_fire(
            EVENT_SCHEDULE_CHANGED,
            {"config_entry_id": self.config_entry.entry_id, **change.as_event_data(language)},
        )

    async def _fetch(self) -> ScheduleRow:
        street = self.config_entry.data[CONF_STREET]
        client_type = self.config_entry.data[CONF_CLIENT_TYPE]
        variant = self.config_entry.data.get(CONF_VARIANT, 0)

        try:
            rows = await self.client.get_rows(street, client_type)
        except DeseuriError as err:
            raise UpdateFailed(str(err)) from err

        if not rows:
            raise UpdateFailed(
                f"{street} ({client_type}) is no longer listed on {SITE_URL}. If the "
                "street was renamed, delete this entry and add the street again"
            )
        if len(rows) == 1:
            if variant > 0 and not self._warned_fallback:
                self._warned_fallback = True
                _LOGGER.warning(
                    "%s: you picked schedule #%d for this street, but the site now "
                    "lists only one; using that one",
                    self.config_entry.title,
                    variant + 1,
                )
            return rows[0]
        if variant < len(rows):
            return rows[variant]
        raise UpdateFailed(
            f"{street} ({client_type}) now has {len(rows)} schedules on the site and "
            f"the one you picked (#{variant + 1}) is gone. Delete this entry and add "
            "the street again to pick one"
        )
