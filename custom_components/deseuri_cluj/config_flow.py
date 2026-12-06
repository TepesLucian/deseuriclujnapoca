"""Config flow for Deșeuri Cluj-Napoca."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .api import DeseuriClient, DeseuriConnectionError, DeseuriError, ScheduleRow
from .const import (
    CLIENT_TYPE_LABELS,
    CONF_CLIENT_TYPE,
    CONF_STREET,
    CONF_UPDATE_INTERVAL,
    CONF_VARIANT,
    DOMAIN,
    MAX_UPDATE_INTERVAL_HOURS,
    MIN_UPDATE_INTERVAL_HOURS,
    lang,
    update_interval,
)
from .schedule import normalize

_LOGGER = logging.getLogger(__name__)

CONF_ROW = "row"
MAX_RESULTS = 500  # the site never returns more than this
MIN_QUERY_LENGTH = 3


class DeseuriConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for a street, then let the user pick their schedule."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> DeseuriOptionsFlow:
        """Options: how often to fetch the schedule."""
        return DeseuriOptionsFlow()

    def __init__(self) -> None:
        self._rows: list[ScheduleRow] = []
        self._query = ""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the street name."""
        errors: dict[str, str] = {}
        if user_input is not None:
            query = user_input[CONF_STREET].strip()
            self._query = query
            if len(normalize(query)) < MIN_QUERY_LENGTH:
                errors[CONF_STREET] = "query_too_short"
            else:
                try:
                    rows = await self._client.search_street(query)
                except DeseuriConnectionError as err:
                    _LOGGER.warning("Setup: searching for %r failed: %s", query, err)
                    errors["base"] = "cannot_connect"
                except DeseuriError as err:
                    _LOGGER.error("Setup: searching for %r failed: %s", query, err)
                    errors["base"] = "unknown"
                else:
                    _LOGGER.debug("Setup: %r matched %d rows", query, len(rows))
                    if not rows:
                        errors[CONF_STREET] = "no_results"
                    elif len(rows) >= MAX_RESULTS:
                        errors[CONF_STREET] = "too_many_results"
                    else:
                        self._rows = rows
                        if len(rows) == 1:
                            return await self._async_create(rows[0])
                        return await self.async_step_pick()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_STREET, default=self._query): TextSelector()}
            ),
            errors=errors,
        )

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the matching row (street, houses or blocks, and schedule)."""
        if user_input is not None:
            return await self._async_create(self._rows[int(user_input[CONF_ROW])])

        language = lang(self.hass.config.language)
        options = [
            SelectOptionDict(value=str(i), label=_row_label(row, language))
            for i, row in enumerate(self._rows)
        ]
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ROW): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            description_placeholders={"count": str(len(self._rows))},
        )

    async def _async_create(self, row: ScheduleRow) -> ConfigFlowResult:
        # Several rows can share a street and client type (different parts of the
        # street). Remember which one by its position among those rows.
        try:
            same = await self._client.get_rows(row.street, row.client_type)
        except DeseuriError as err:
            _LOGGER.warning(
                "Setup: looking up %s (%s) again failed: %s", row.street, row.client_type, err
            )
            return self.async_abort(reason="cannot_connect")
        variant = same.index(row) if row in same else 0

        await self.async_set_unique_id(f"{row.client_type}|{row.street}|{variant}")
        self._abort_if_unique_id_configured()

        label = CLIENT_TYPE_LABELS[lang(self.hass.config.language)].get(
            row.client_type, row.client_type
        )
        title = f"{row.street} ({label})"
        if len(same) > 1:
            title = f"{title} #{variant + 1}"
        return self.async_create_entry(
            title=title,
            data={
                CONF_STREET: row.street,
                CONF_CLIENT_TYPE: row.client_type,
                CONF_VARIANT: variant,
            },
        )

    @property
    def _client(self) -> DeseuriClient:
        return DeseuriClient(async_get_clientsession(self.hass))


class DeseuriOptionsFlow(OptionsFlow):
    """Change how often the schedule is fetched."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_UPDATE_INTERVAL: int(user_input[CONF_UPDATE_INTERVAL])}
            )

        current = int(update_interval(self.config_entry.options).total_seconds() // 3600)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_UPDATE_INTERVAL, default=current): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_UPDATE_INTERVAL_HOURS,
                            max=MAX_UPDATE_INTERVAL_HOURS,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="h",
                        )
                    )
                }
            ),
        )


# Short stream names for the row picker, in residual, paper, plastic, glass order.
_ROW_STREAMS: dict[str, tuple[str, str, str, str]] = {
    "en": ("residual", "paper", "plastic", "glass"),
    "ro": ("rezidual", "carton", "plastic", "sticlă"),
    "hu": ("vegyes", "papír", "műanyag", "üveg"),
}


def _row_label(row: ScheduleRow, language: str) -> str:
    client = CLIENT_TYPE_LABELS[language].get(row.client_type, row.client_type)
    days = (row.residual_days, row.paper_days, row.plastic_days, row.glass_days)
    parts = (f"{name} {day}" for name, day in zip(_ROW_STREAMS[language], days, strict=True))
    return f"{row.street} — {client} — " + " · ".join(parts)
