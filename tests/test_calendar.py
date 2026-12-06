"""Tests for the calendar entities and the events they generate."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant

from custom_components.deseuri_cluj.api import SEARCH_URL, ScheduleRow

from .conftest import FakeSite, row

TZ = ZoneInfo("Europe/Bucharest")
AddEntry = Callable[..., Awaitable[MockConfigEntry]]

RESIDUAL = "calendar.str_test_cs_residual_waste"
PAPER = "calendar.str_test_cs_paper_and_cardboard"
PLASTIC = "calendar.str_test_cs_plastic_and_metal"
GLASS = "calendar.str_test_cs_glass"


@pytest.fixture
def setup_row(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
    bucharest: None,
) -> Callable[..., Awaitable[MockConfigEntry]]:
    """Serve one row for "Str. Test" and set it up, with the clock at `now`."""

    async def _setup(
        now: datetime = datetime(2026, 12, 3, 12, 0, tzinfo=TZ), **kwargs: str
    ) -> MockConfigEntry:
        freezer.move_to(now)
        fake = FakeSite([row(street="Str. Test", **kwargs)])
        aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
        return await add_entry("Str. Test", "CS", 0)

    return _setup


async def get_events(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> list[dict[str, Any]]:
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": entity_id, "start_date_time": start, "end_date_time": end},
        blocking=True,
        return_response=True,
    )
    return response[entity_id]["events"]


def entity(hass: HomeAssistant, entity_id: str):
    return hass.data["entity_components"]["calendar"].get_entity(entity_id)


async def move_to(hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: datetime) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass, when)
    await hass.async_block_till_done()


# --- entities ---------------------------------------------------------------------


async def test_four_calendars(hass: HomeAssistant, setup_row) -> None:
    await setup_row()
    assert sorted(hass.states.async_entity_ids("calendar")) == sorted(
        [RESIDUAL, PAPER, PLASTIC, GLASS]
    )


async def test_calendars_are_named_in_romanian(
    hass: HomeAssistant, setup_row
) -> None:
    hass.config.language = "ro"
    await setup_row()
    assert sorted(hass.states.async_entity_ids("calendar")) == [
        "calendar.str_test_cs_deseu_rezidual",
        "calendar.str_test_cs_hartie_si_carton",
        "calendar.str_test_cs_plastic_si_metal",
        "calendar.str_test_cs_sticla",
    ]


async def test_calendars_are_named_in_hungarian(
    hass: HomeAssistant, setup_row
) -> None:
    hass.config.language = "hu"
    await setup_row()
    assert sorted(hass.states.async_entity_ids("calendar")) == [
        "calendar.str_test_cs_muanyag_es_fem",
        "calendar.str_test_cs_papir_es_karton",
        "calendar.str_test_cs_uveg",
        "calendar.str_test_cs_vegyes_hulladek",
    ]


# --- timed events (shift with hours) -----------------------------------------------


async def test_day_shift_events(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Joi", residual_shift="1 / 06:00 - 18:00")
    events = await get_events(
        hass, RESIDUAL, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
    )
    assert [(e["start"], e["end"]) for e in events] == [
        ("2026-12-03T06:00:00+02:00", "2026-12-03T18:00:00+02:00"),
        ("2026-12-10T06:00:00+02:00", "2026-12-10T18:00:00+02:00"),
        ("2026-12-17T06:00:00+02:00", "2026-12-17T18:00:00+02:00"),
        ("2026-12-24T06:00:00+02:00", "2026-12-24T18:00:00+02:00"),
        ("2026-12-31T06:00:00+02:00", "2026-12-31T18:00:00+02:00"),
    ]
    first = events[0]
    assert first["summary"] == "Residual waste"
    assert first["location"] == "Str. Test"
    assert first["description"] == (
        "Joi\nSchimb / interval: 1 / 06:00 - 18:00\nhttps://e-primariaclujnapoca.ro/deseuri/"
    )


async def test_day_shift_state(
    hass: HomeAssistant, setup_row, freezer: FrozenDateTimeFactory
) -> None:
    await setup_row(now=datetime(2026, 12, 3, 5, 0, tzinfo=TZ), residual="Joi")
    state = hass.states.get(RESIDUAL)
    assert state.state == STATE_OFF
    assert state.attributes["message"] == "Residual waste"
    assert state.attributes["start_time"] == "2026-12-03 06:00:00"
    assert state.attributes["end_time"] == "2026-12-03 18:00:00"
    assert state.attributes["all_day"] is False

    await move_to(hass, freezer, datetime(2026, 12, 3, 9, 0, tzinfo=TZ))
    assert hass.states.get(RESIDUAL).state == STATE_ON

    await move_to(hass, freezer, datetime(2026, 12, 3, 19, 0, tzinfo=TZ))
    state = hass.states.get(RESIDUAL)
    assert state.state == STATE_OFF
    assert state.attributes["start_time"] == "2026-12-10 06:00:00"


async def test_overnight_shift_events(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Ma-J-S", residual_shift="3 / 22:00 - 06:00")
    events = await get_events(
        hass, RESIDUAL, datetime(2026, 12, 7, tzinfo=TZ), datetime(2026, 12, 14, tzinfo=TZ)
    )
    assert [(e["start"], e["end"]) for e in events] == [
        ("2026-12-08T22:00:00+02:00", "2026-12-09T06:00:00+02:00"),
        ("2026-12-10T22:00:00+02:00", "2026-12-11T06:00:00+02:00"),
        ("2026-12-12T22:00:00+02:00", "2026-12-13T06:00:00+02:00"),
    ]


async def test_overnight_event_started_before_range(hass: HomeAssistant, setup_row) -> None:
    """An event that began the evening before the range is still returned."""
    await setup_row(residual="Ma-J-S", residual_shift="3 / 22:00 - 06:00")
    events = await get_events(
        hass, RESIDUAL, datetime(2026, 12, 9, 0, 0, tzinfo=TZ), datetime(2026, 12, 9, 12, tzinfo=TZ)
    )
    assert [e["start"] for e in events] == ["2026-12-08T22:00:00+02:00"]


async def test_overnight_state(
    hass: HomeAssistant, setup_row, freezer: FrozenDateTimeFactory
) -> None:
    await setup_row(residual="Ma-J-S", residual_shift="3 / 22:00 - 06:00")
    state = hass.states.get(RESIDUAL)
    assert state.state == STATE_OFF
    assert state.attributes["start_time"] == "2026-12-03 22:00:00"
    assert state.attributes["end_time"] == "2026-12-04 06:00:00"

    # Friday 03:00: still inside Thursday night's window.
    await move_to(hass, freezer, datetime(2026, 12, 4, 3, 0, tzinfo=TZ))
    state = hass.states.get(RESIDUAL)
    assert state.state == STATE_ON
    assert state.attributes["start_time"] == "2026-12-03 22:00:00"

    await move_to(hass, freezer, datetime(2026, 12, 4, 7, 0, tzinfo=TZ))
    state = hass.states.get(RESIDUAL)
    assert state.state == STATE_OFF
    assert state.attributes["start_time"] == "2026-12-05 22:00:00"


async def test_recycling_streams_use_recycling_shift(hass: HomeAssistant, setup_row) -> None:
    await setup_row(
        residual_shift="1 / 06:00 - 18:00",
        paper="Vineri",
        plastic="Luni",
        glass="Sambata",
        recycling_shift="3 / 22:00 - 06:00",
    )
    start, end = datetime(2026, 12, 7, tzinfo=TZ), datetime(2026, 12, 14, tzinfo=TZ)
    assert [e["start"] for e in await get_events(hass, PAPER, start, end)] == [
        "2026-12-11T22:00:00+02:00"
    ]
    assert [e["start"] for e in await get_events(hass, PLASTIC, start, end)] == [
        "2026-12-07T22:00:00+02:00"
    ]
    glass = await get_events(hass, GLASS, start, end)
    assert [e["start"] for e in glass] == ["2026-12-12T22:00:00+02:00"]
    assert [e["summary"] for e in glass] == ["Glass"]


# --- all-day events (shift without hours) ------------------------------------------


async def test_all_day_events(hass: HomeAssistant, setup_row) -> None:
    await setup_row(paper="Marti, Vineri", recycling_shift="2 /")
    events = await get_events(
        hass, PAPER, datetime(2026, 12, 7, tzinfo=TZ), datetime(2026, 12, 14, tzinfo=TZ)
    )
    assert [(e["start"], e["end"]) for e in events] == [
        ("2026-12-08", "2026-12-09"),
        ("2026-12-11", "2026-12-12"),
    ]
    assert events[0]["description"] == (
        "Marti, Vineri\nSchimb / interval: 2 /\nhttps://e-primariaclujnapoca.ro/deseuri/"
    )


async def test_all_day_without_shift(hass: HomeAssistant, setup_row) -> None:
    await setup_row(paper="Vineri", recycling_shift="")
    [event] = await get_events(
        hass, PAPER, datetime(2026, 12, 7, tzinfo=TZ), datetime(2026, 12, 14, tzinfo=TZ)
    )
    assert event["description"] == "Vineri\nhttps://e-primariaclujnapoca.ro/deseuri/"


async def test_all_day_state(
    hass: HomeAssistant, setup_row, freezer: FrozenDateTimeFactory
) -> None:
    await setup_row(now=datetime(2026, 12, 4, 0, 30, tzinfo=TZ), paper="Vineri", recycling_shift="1 /")
    state = hass.states.get(PAPER)
    assert state.state == STATE_ON
    assert state.attributes["all_day"] is True
    assert state.attributes["start_time"] == "2026-12-04 00:00:00"


# --- recurrence -------------------------------------------------------------------


async def test_daily(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Zilnic L-D")
    events = await get_events(
        hass, RESIDUAL, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
    )
    assert len(events) == 31
    assert len({e["start"] for e in events}) == 31


async def test_glass_first_and_third(hass: HomeAssistant, setup_row) -> None:
    await setup_row(glass="Miercuri 1-3")
    events = await get_events(
        hass, GLASS, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 3, 1, tzinfo=TZ)
    )
    assert [e["start"][:10] for e in events] == [
        "2026-12-02",
        "2026-12-16",
        "2027-01-06",
        "2027-01-20",
        "2027-02-03",
        "2027-02-17",
    ]


async def test_glass_second_and_fourth(hass: HomeAssistant, setup_row) -> None:
    await setup_row(glass="Joi 2-4")
    events = await get_events(
        hass, GLASS, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
    )
    assert [e["start"][:10] for e in events] == ["2026-12-10", "2026-12-24"]


async def test_next_glass_more_than_two_weeks_away(hass: HomeAssistant, setup_row) -> None:
    # After the 3rd Wednesday of December the next one is the 1st of January (21 days).
    await setup_row(now=datetime(2026, 12, 17, 12, 0, tzinfo=TZ), glass="Miercuri 1-3")
    assert hass.states.get(GLASS).attributes["start_time"] == "2027-01-06 06:00:00"


# --- time zones ---------------------------------------------------------------------


async def test_summer_time(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Luni", residual_shift="3 / 22:00 - 06:00")
    [event] = await get_events(
        hass, RESIDUAL, datetime(2027, 7, 5, tzinfo=TZ), datetime(2027, 7, 6, tzinfo=TZ)
    )
    assert event["start"] == "2027-07-05T22:00:00+03:00"
    assert event["end"] == "2027-07-06T06:00:00+03:00"


async def test_dst_change_night(hass: HomeAssistant, setup_row) -> None:
    # Clocks go back on Sunday 2027-10-31 at 04:00 EEST: the night is an hour longer.
    await setup_row(residual="S", residual_shift="3 / 22:00 - 06:00")
    [event] = await get_events(
        hass, RESIDUAL, datetime(2027, 10, 30, tzinfo=TZ), datetime(2027, 10, 31, tzinfo=TZ)
    )
    assert event["start"] == "2027-10-30T22:00:00+03:00"
    assert event["end"] == "2027-10-31T06:00:00+02:00"


async def test_schedule_stays_in_cluj_time(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """With HA set to another time zone, collections still happen at Cluj local time."""
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to(datetime(2026, 12, 3, 12, 0, tzinfo=TZ))
    fake = FakeSite([row(street="Str. Test", residual="Joi")])
    aioclient_mock.post(SEARCH_URL, side_effect=fake.handle)
    await add_entry("Str. Test", "CS", 0)
    utc = ZoneInfo("UTC")
    [event] = await get_events(
        hass, RESIDUAL, datetime(2026, 12, 10, tzinfo=utc), datetime(2026, 12, 11, tzinfo=utc)
    )
    # 06:00-18:00 in Cluj is 04:00-16:00 UTC in winter.
    assert datetime.fromisoformat(event["start"]) == datetime(2026, 12, 10, 4, tzinfo=utc)
    assert datetime.fromisoformat(event["end"]) == datetime(2026, 12, 10, 16, tzinfo=utc)


# --- titles ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("language", "titles"),
    [
        ("en", ["Residual waste", "Paper and cardboard", "Plastic and metal", "Glass"]),
        ("ro", ["Deșeu rezidual", "Hârtie și carton", "Plastic și metal", "Sticlă"]),
        ("hu", ["Vegyes hulladék", "Papír és karton", "Műanyag és fém", "Üveg"]),
        ("de", ["Residual waste", "Paper and cardboard", "Plastic and metal", "Glass"]),
    ],
)
async def test_event_titles(
    hass: HomeAssistant, setup_row, language: str, titles: list[str]
) -> None:
    hass.config.language = language
    await setup_row(
        residual="Zilnic L-D", paper="Zilnic L-D", plastic="Zilnic L-D", glass="Zilnic L-D"
    )
    entity_ids = sorted(hass.states.async_entity_ids("calendar"))
    found = set()
    for entity_id in entity_ids:
        state = hass.states.get(entity_id)
        found.add(state.attributes["message"])
    assert found == set(titles)


# --- missing or odd data -----------------------------------------------------------


async def test_empty_day_has_no_events(hass: HomeAssistant, setup_row) -> None:
    await setup_row(glass="")
    state = hass.states.get(GLASS)
    assert state.state == STATE_OFF
    assert "start_time" not in state.attributes
    assert await get_events(
        hass, GLASS, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
    ) == []


async def test_unknown_day_format_is_logged_once(
    hass: HomeAssistant, setup_row, caplog
) -> None:
    await setup_row(glass="La cerere")
    for _ in range(3):
        assert await get_events(
            hass, GLASS, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
        ) == []
    assert caplog.text.count("cannot understand the glass collection days 'La cerere'") == 1
    # The other calendars are unaffected.
    assert hass.states.get(RESIDUAL).attributes["message"] == "Residual waste"

    # A different unknown value is logged again.
    entry_entity = entity(hass, GLASS)
    entry_entity.coordinator.data = row(street="Str. Test", glass="Ocazional")
    await get_events(hass, GLASS, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ))
    assert "'Ocazional'" in caplog.text


async def test_no_data(hass: HomeAssistant, setup_row) -> None:
    await setup_row()
    calendar = entity(hass, RESIDUAL)
    calendar.coordinator.data = None
    assert calendar.event is None
    assert await calendar.async_get_events(
        hass, datetime(2026, 12, 1, tzinfo=TZ), datetime(2027, 1, 1, tzinfo=TZ)
    ) == []


async def test_long_range_is_capped(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Zilnic L-D")
    calendar = entity(hass, RESIDUAL)
    start = datetime(2026, 12, 1, tzinfo=TZ)
    events = await calendar.async_get_events(hass, start, start + timedelta(days=3650))
    assert len(events) == 750
    assert events[-1].start_datetime_local < start + timedelta(days=751)


async def test_range_bounds_are_respected(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Zilnic L-D", residual_shift="1 / 06:00 - 18:00")
    calendar = entity(hass, RESIDUAL)
    # 18:00 to 06:00 the next day touches no collection window.
    events = await calendar.async_get_events(
        hass, datetime(2026, 12, 3, 18, 0, tzinfo=TZ), datetime(2026, 12, 4, 6, 0, tzinfo=TZ)
    )
    assert events == []


async def test_uids_are_stable_and_unique(hass: HomeAssistant, setup_row) -> None:
    await setup_row(residual="Zilnic L-D", paper="Zilnic L-D")
    start, end = datetime(2026, 12, 1, tzinfo=TZ), datetime(2026, 12, 8, tzinfo=TZ)

    async def uids(entity_id: str) -> list[str]:
        return [e.uid for e in await entity(hass, entity_id).async_get_events(hass, start, end)]

    first, again, paper = await uids(RESIDUAL), await uids(RESIDUAL), await uids(PAPER)
    assert len(set(first)) == len(first) == 7
    assert first == again
    assert not set(first) & set(paper)
    assert first[0] == "CS|Str. Test|0|residual|2026-12-01"


def test_row_helper_matches_site_columns() -> None:
    r = row()
    assert isinstance(r, ScheduleRow)
    assert r.recycling_shift == "1 / 06:00 - 18:00"
