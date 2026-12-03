"""Shared fixtures."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import astuple
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from homeassistant.core import HomeAssistant

from custom_components.deseuri_cluj.api import SEARCH_URL, ScheduleRow, parse_results
from custom_components.deseuri_cluj.const import (
    CONF_CLIENT_TYPE,
    CONF_STREET,
    CONF_VARIANT,
    DOMAIN,
)
from custom_components.deseuri_cluj.schedule import normalize

FIXTURES = Path(__file__).parent / "fixtures"
HEADER = (
    "Tip client",
    "Denumire artera",
    "Zi colectare deseu rezidual",
    "Schimb/interval colectare deseu rezidual",
    "Zi colectare reciclabil - Carton",
    "Zi colectare reciclabil - Plastic Metal",
    "Zi colectare reciclabil - Sticla",
    "Schimb/interval colectare deseu reciclabil",
)


def load_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def render_html(rows: list[ScheduleRow]) -> str:
    """Render rows the way search-new.php does."""

    def tr(cells, cls=""):
        tds = "".join(f'\n\t\t\t<td class="width">{escape(c)}</td>' for c in cells)
        return f"\t\t<tr{cls}>{tds}\n\t\t</tr>\n"

    body = tr(HEADER, ' class="yellow"') + "".join(tr(astuple(r)) for r in rows)
    return f'<table class="bigtb" border=\'0\'>\n{body}</table>\n<br><br><br><br><br>'


def row(
    street: str = "Str. Test",
    client_type: str = "CS",
    residual: str = "Joi",
    residual_shift: str = "1 / 06:00 - 18:00",
    paper: str = "Vineri",
    plastic: str = "Luni",
    glass: str = "Miercuri 1-3",
    recycling_shift: str = "1 / 06:00 - 18:00",
) -> ScheduleRow:
    return ScheduleRow(
        client_type, street, residual, residual_shift, paper, plastic, glass, recycling_shift
    )


class FakeSite:
    """Behaves like the real search endpoint.

    The site matches the query as a substring of the street name *without* its
    prefix ("orastiei" finds "Str. Orastiei", "str. orastiei" finds nothing) and
    returns at most 500 rows.
    """

    def __init__(self, rows: list[ScheduleRow]) -> None:
        self.rows = rows
        self.queries: list[str] = []
        self.status = 200
        self.exc: Exception | None = None
        self.body: str | None = None
        # Fail every request after this many have succeeded (None = never).
        self.fail_after: int | None = None

    async def handle(self, method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        query = data["searchq"] if isinstance(data, dict) else parse_qs(data)["searchq"][0]
        self.queries.append(query)
        if self.fail_after is not None and len(self.queries) > self.fail_after:
            return AiohttpClientMockResponse(method, url, exc=self.exc or TimeoutError())
        if self.exc is not None:
            return AiohttpClientMockResponse(method, url, exc=self.exc)
        if self.body is not None:
            return AiohttpClientMockResponse(method, url, status=self.status, text=self.body)
        found = [
            r
            for r in self.rows
            if normalize(query) in normalize(r.street.partition(" ")[2] or r.street)
        ][:500]
        return AiohttpClientMockResponse(
            method, url, status=self.status, text=render_html(found)
        )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/ in every test."""
    yield


@pytest.fixture(autouse=True)
def reset_warn_once() -> None:
    """Warnings logged once per run start fresh in every test."""
    from custom_components.deseuri_cluj import api

    api._warned_headers.clear()


@pytest.fixture
async def bucharest(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Bucharest")


@pytest.fixture
def site_rows() -> list[ScheduleRow]:
    """Real rows captured from the site: Calea Dorobantilor and Str. Orastiei."""
    return parse_results(load_fixture("dorobantilor.html")) + parse_results(
        load_fixture("orastiei.html")
    )


@pytest.fixture
def site(aioclient_mock: AiohttpClientMocker, site_rows: list[ScheduleRow]) -> FakeSite:
    fake = FakeSite(site_rows)
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    return fake


@pytest.fixture
def add_entry(
    hass: HomeAssistant,
) -> Callable[..., Awaitable[MockConfigEntry]]:
    """Add and set up a config entry directly, without the config flow."""

    async def _add(
        street: str = "Calea Dorobantilor",
        client_type: str = "CS",
        variant: int = 0,
        title: str | None = None,
    ) -> MockConfigEntry:
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=title or f"{street} ({client_type})",
            unique_id=f"{client_type}|{street}|{variant}",
            data={CONF_STREET: street, CONF_CLIENT_TYPE: client_type, CONF_VARIANT: variant},
        )
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry

    return _add
