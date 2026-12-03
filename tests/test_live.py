"""Checks against the real site. Skipped unless DESEURI_LIVE=1 (CI runs them weekly)."""

from __future__ import annotations

import os

import aiohttp
import pytest
import pytest_socket

from custom_components.deseuri_cluj.api import DeseuriClient
from custom_components.deseuri_cluj.schedule import parse_days, parse_shift

pytestmark = pytest.mark.skipif(
    os.environ.get("DESEURI_LIVE") != "1", reason="set DESEURI_LIVE=1 to query the real site"
)

# A few streets with different prefixes and schedule styles.
STREETS = [
    ("Calea Dorobantilor", "CS"),
    ("Calea Dorobantilor", "AP"),
    ("Str. Orastiei", "CS"),
]


@pytest.fixture
def socket_enabled():
    pytest_socket.enable_socket()
    pytest_socket.socket_allow_hosts(["e-primariaclujnapoca.ro"], allow_unix_socket=True)
    yield
    pytest_socket.disable_socket()


@pytest.mark.parametrize(("street", "client_type"), STREETS)
async def test_street_is_listed_and_parses(socket_enabled, street: str, client_type: str) -> None:
    async with aiohttp.ClientSession() as session:
        rows = await DeseuriClient(session).get_rows(street, client_type)
    assert rows, f"{street} ({client_type}) not found on the site"
    for row in rows:
        for days in (row.residual_days, row.paper_days, row.plastic_days, row.glass_days):
            parse_days(days)  # raises on an unknown format
        assert parse_shift(row.residual_shift).number is not None
        assert parse_shift(row.recycling_shift).number is not None
