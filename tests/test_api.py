"""Tests for the site client and HTML parser."""

from __future__ import annotations

import aiohttp
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.deseuri_cluj.api import (
    DeseuriClient,
    DeseuriConnectionError,
    SEARCH_URL,
    DeseuriParseError,
    ScheduleRow,
    _search_terms,
    parse_results,
)

from .conftest import FakeSite, load_fixture, render_html, row


@pytest.fixture
async def client(hass: HomeAssistant, aioclient_mock) -> DeseuriClient:
    return DeseuriClient(async_get_clientsession(hass))


# --- parse_results -----------------------------------------------------------


def test_parse_real_response() -> None:
    rows = parse_results(load_fixture("dorobantilor.html"))
    assert rows == [
        ScheduleRow(
            "CS",
            "Calea Dorobantilor",
            "Ma-J-S",
            "3 / 22:00 - 06:00",
            "Miercuri",
            "Luni",
            "Vineri",
            "3 / 22:00 - 06:00",
        ),
        ScheduleRow(
            "AP",
            "Calea Dorobantilor",
            "Zilnic L-D",
            "1 / 06:00 - 18:00",
            "Zilnic L-D",
            "Zilnic L-D",
            "Zilnic L-D",
            "1 / 06:00 - 18:00",
        ),
    ]


def test_parse_keeps_site_order() -> None:
    rows = parse_results(load_fixture("orastiei.html"))
    assert [(r.client_type, r.residual_days) for r in rows] == [
        ("CS", "Joi"),
        ("AP", "Zilnic L-D"),
        ("CS", "Vineri"),
    ]


def test_parse_round_trip() -> None:
    rows = [row(street="Str. A"), row(street="Str. B", client_type="AP")]
    assert parse_results(render_html(rows)) == rows


def test_parse_header_only() -> None:
    assert parse_results(render_html([])) == []


def test_parse_entities_and_whitespace() -> None:
    html = (
        "<table><tr><td>CS</td><td>Str.\n   Avram&nbsp;Iancu &amp; Co</td>"
        "<td> Joi </td><td>1 /</td><td>Vineri</td><td>Luni</td><td>Sambata</td>"
        "<td>1 /</td></tr></table>"
    )
    [parsed] = parse_results(html)
    assert parsed.street == "Str. Avram Iancu & Co"
    assert parsed.residual_days == "Joi"


def test_parse_skips_short_rows() -> None:
    html = "<table><tr><td>Nu exista</td></tr></table>"
    assert parse_results(html) == []


def test_parse_ignores_cells_outside_rows() -> None:
    html = "<table><td>stray</td></table>"
    assert parse_results(html) == []


@pytest.mark.parametrize(
    "html", ["", "<html><body>Service unavailable</body></html>", "Eroare SQL"]
)
def test_parse_without_table(html: str) -> None:
    with pytest.raises(DeseuriParseError):
        parse_results(html)


def test_row_key() -> None:
    assert row(street="Str. X", client_type="AP").key == ("AP", "Str. X")


# --- search terms --------------------------------------------------------------


@pytest.mark.parametrize(
    ("street", "terms"),
    [
        ("Str. Orastiei", ["Str. Orastiei", "Orastiei"]),
        ("Calea Dorobantilor", ["Calea Dorobantilor", "Dorobantilor"]),
        ("Str. Septimiu Albini", ["Str. Septimiu Albini", "Septimiu Albini"]),
        ("Coastei", ["Coastei"]),
        ("  Bd. Eroilor  ", ["  Bd. Eroilor  ", "Eroilor"]),
    ],
)
def test_search_terms(street: str, terms: list[str]) -> None:
    assert _search_terms(street) == terms


# --- client --------------------------------------------------------------------


async def test_search_sends_form(client: DeseuriClient, site: FakeSite, aioclient_mock) -> None:
    rows = await client.search("  Orăștiei ")
    assert len(rows) == 3
    method, url, data, _ = aioclient_mock.mock_calls[0]
    assert method.lower() == "post"
    assert str(url) == "https://e-primariaclujnapoca.ro/deseuri/search-new.php"
    assert data == {"searchq": "orastiei", "campuri": "0"}


async def test_search_http_error(client: DeseuriClient, site: FakeSite) -> None:
    site.status = 503
    with pytest.raises(DeseuriConnectionError):
        await client.search("orastiei")


@pytest.mark.parametrize(
    "exc", [aiohttp.ClientConnectionError("down"), TimeoutError()]
)
async def test_search_network_error(
    client: DeseuriClient, site: FakeSite, exc: Exception
) -> None:
    site.exc = exc
    with pytest.raises(DeseuriConnectionError):
        await client.search("orastiei")


async def test_search_unexpected_page(client: DeseuriClient, site: FakeSite) -> None:
    site.body = "<html><body>Mentenanta</body></html>"
    with pytest.raises(DeseuriParseError):
        await client.search("orastiei")


async def test_get_rows_filters_exactly(client: DeseuriClient, aioclient_mock) -> None:
    fake = FakeSite(
        [
            row(street="Str. Orastiei", residual="Joi"),
            row(street="Str. Orastiei", client_type="AP", residual="Zilnic L-D"),
            row(street="Str. Orastiei Noi", residual="Luni"),
            row(street="Str. Orastiei", residual="Vineri"),
        ]
    )
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    rows = await client.get_rows("Str. Orastiei", "CS")
    assert [r.residual_days for r in rows] == ["Joi", "Vineri"]


async def test_get_rows_retries_without_prefix(
    client: DeseuriClient, site: FakeSite
) -> None:
    rows = await client.get_rows("Str. Orastiei", "CS")
    assert len(rows) == 2
    # The site finds nothing for the full name, so the prefix is dropped.
    assert site.queries == ["str. orastiei", "orastiei"]


async def test_get_rows_full_name_first(client: DeseuriClient, aioclient_mock) -> None:
    fake = FakeSite([row(street="Coastei")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    assert len(await client.get_rows("Coastei", "CS")) == 1
    assert fake.queries == ["coastei"]


async def test_get_rows_not_found(client: DeseuriClient, site: FakeSite) -> None:
    assert await client.get_rows("Str. Inexistenta", "CS") == []
    assert site.queries == ["str. inexistenta", "inexistenta"]


async def test_get_rows_wrong_type(client: DeseuriClient, site: FakeSite) -> None:
    assert await client.get_rows("Str. Orastiei", "XX") == []


async def test_search_street_retries_without_prefix(
    client: DeseuriClient, site: FakeSite
) -> None:
    assert len(await client.search_street("Str. Orastiei")) == 3
    assert site.queries == ["str. orastiei", "orastiei"]


async def test_search_street_stops_at_first_hit(client: DeseuriClient, site: FakeSite) -> None:
    assert len(await client.search_street("Orastiei")) == 3
    assert site.queries == ["orastiei"]


async def test_search_street_nothing(client: DeseuriClient, site: FakeSite) -> None:
    assert await client.search_street("Str. Inexistenta") == []
    assert site.queries == ["str. inexistenta", "inexistenta"]
