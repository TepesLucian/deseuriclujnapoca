"""Parsing of day and shift strings and date generation (no Home Assistant needed)."""

from __future__ import annotations

from datetime import date, time, timedelta
import json

import pytest

from custom_components.deseuri_cluj.schedule import (
    DayRule,
    normalize,
    parse_days,
    parse_shift,
)

from .conftest import FIXTURES

MON, TUE, WED, THU, FRI, SAT, SUN = range(7)
SITE_VALUES = json.loads((FIXTURES / "site_values.json").read_text(encoding="utf-8"))


# --- normalize ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Orăștiei", "orastiei"),
        ("Sâmbătă", "sambata"),
        ("ÎNTRE   Lacuri ", "intre lacuri"),
        ("Str. Avram Iancu", "str. avram iancu"),
        ("", ""),
    ],
)
def test_normalize(text: str, expected: str) -> None:
    assert normalize(text) == expected


# --- parse_days -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "weekdays", "occurrences"),
    [
        ("Luni", {MON}, None),
        ("Marti", {TUE}, None),
        ("Marți", {TUE}, None),
        ("Miercuri", {WED}, None),
        ("Joi", {THU}, None),
        ("Vineri", {FRI}, None),
        ("Sambata", {SAT}, None),
        ("Sâmbătă", {SAT}, None),
        ("Duminica", {SUN}, None),
        ("  JOI  ", {THU}, None),
        ("Marti, Vineri", {TUE, FRI}, None),
        ("Luni; Joi", {MON, THU}, None),
        ("Luni / Joi", {MON, THU}, None),
        ("L-Mi-Vi", {MON, WED, FRI}, None),
        ("Ma-J-S", {TUE, THU, SAT}, None),
        ("L - Mi - Vi", {MON, WED, FRI}, None),
        ("Zilnic L-D", set(range(7)), None),
        ("Zilnic", set(range(7)), None),
        ("Zilnic L-Vi", {MON, TUE, WED, THU, FRI}, None),
        ("Zilnic Vi-L", {FRI, SAT, SUN, MON}, None),
        ("Miercuri 1-3", {WED}, {1, 3}),
        ("Joi 2-4", {THU}, {2, 4}),
        ("Joi 1-3", {THU}, {1, 3}),
        ("Vineri 1-3", {FRI}, {1, 3}),
        ("Vineri 2 - 4", {FRI}, {2, 4}),
        ("Luni 1", {MON}, {1}),
    ],
)
def test_parse_days(text: str, weekdays: set[int], occurrences: set[int] | None) -> None:
    rule = parse_days(text)
    assert rule is not None
    assert rule.weekdays == frozenset(weekdays)
    assert rule.occurrences == (None if occurrences is None else frozenset(occurrences))


@pytest.mark.parametrize("text", ["", "   ", "-", "--"])
def test_parse_days_empty(text: str) -> None:
    assert parse_days(text) is None


@pytest.mark.parametrize(
    "text",
    ["La cerere", "Zilnic L", "Zilnic X-D", ",", "Luni, Xyz", "Ocazional 1-3"],
)
def test_parse_days_unknown(text: str) -> None:
    with pytest.raises(ValueError):
        parse_days(text)


@pytest.mark.parametrize("text", SITE_VALUES["days"])
def test_every_day_value_on_the_site_parses(text: str) -> None:
    """Regression set: every collection-day string the site used when this was written."""
    assert parse_days(text) is not None


# --- DayRule ------------------------------------------------------------------


def test_weekly_dates() -> None:
    rule = parse_days("Ma-J-S")
    got = list(rule.dates(date(2026, 12, 1), date(2026, 12, 8)))
    assert got == [date(2026, 12, 1), date(2026, 12, 3), date(2026, 12, 5)]


def test_dates_end_is_exclusive() -> None:
    rule = parse_days("Joi")
    assert list(rule.dates(date(2026, 12, 3), date(2026, 12, 3))) == []
    assert list(rule.dates(date(2026, 12, 3), date(2026, 12, 4))) == [date(2026, 12, 3)]


def test_daily_dates() -> None:
    rule = parse_days("Zilnic L-D")
    got = list(rule.dates(date(2026, 12, 1), date(2027, 1, 1)))
    assert len(got) == 31


def test_nth_weekday_of_month() -> None:
    # December 2026: Wednesdays are 2, 9, 16, 23, 30.
    first_third = parse_days("Miercuri 1-3")
    second_fourth = parse_days("Miercuri 2-4")
    start, end = date(2026, 12, 1), date(2027, 1, 1)
    assert list(first_third.dates(start, end)) == [date(2026, 12, 2), date(2026, 12, 16)]
    assert list(second_fourth.dates(start, end)) == [date(2026, 12, 9), date(2026, 12, 23)]
    # The 5th Wednesday (30th) belongs to neither.
    assert not first_third.matches(date(2026, 12, 30))
    assert not second_fourth.matches(date(2026, 12, 30))


def test_nth_weekday_covers_every_week_but_the_fifth() -> None:
    """1-3 and 2-4 together give one pickup in each of the first four weeks."""
    a, b = parse_days("Joi 1-3"), parse_days("Joi 2-4")
    day = date(2026, 1, 1)
    while day < date(2028, 1, 1):
        if day.weekday() == THU:
            nth = (day.day - 1) // 7 + 1
            assert a.matches(day) == (nth in (1, 3))
            assert b.matches(day) == (nth in (2, 4))
            assert not (a.matches(day) and b.matches(day))
        else:
            assert not a.matches(day) and not b.matches(day)
        day += timedelta(days=1)


def test_nth_weekday_across_month_boundary() -> None:
    rule = parse_days("Vineri 1-3")
    got = list(rule.dates(date(2027, 1, 20), date(2027, 2, 28)))
    # Jan 2027 Fridays: 1, 8, 15, 22, 29. Feb 2027 Fridays: 5, 12, 19, 26.
    assert got == [date(2027, 2, 5), date(2027, 2, 19)]


def test_day_rule_is_hashable() -> None:
    assert len({DayRule(frozenset({MON})), DayRule(frozenset({MON}))}) == 1


# --- parse_shift ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "number", "start", "end", "has_window", "overnight"),
    [
        ("1 / 06:00 - 18:00", 1, time(6), time(18), True, False),
        ("3 / 22:00 - 06:00", 3, time(22), time(6), True, True),
        ("3 / 06:00 - 18:00", 3, time(6), time(18), True, False),
        ("1 / 22:00 - 06:00", 1, time(22), time(6), True, True),
        ("2 / 6:30 - 14:30", 2, time(6, 30), time(14, 30), True, False),
        ("1/06:00-18:00", 1, time(6), time(18), True, False),
        ("06:00 - 18:00", None, time(6), time(18), True, False),
        ("1 / 00:00 - 24:00", 1, time(0), time(0), True, True),
        ("1 /", 1, None, None, False, False),
        ("2 /", 2, None, None, False, False),
        ("3", 3, None, None, False, False),
        ("", None, None, None, False, False),
        ("necunoscut", None, None, None, False, False),
    ],
)
def test_parse_shift(
    text: str,
    number: int | None,
    start: time | None,
    end: time | None,
    has_window: bool,
    overnight: bool,
) -> None:
    shift = parse_shift(text)
    assert (shift.number, shift.start, shift.end) == (number, start, end)
    assert shift.has_window is has_window
    assert shift.overnight is overnight


def test_parse_shift_none() -> None:
    assert parse_shift(None).number is None  # type: ignore[arg-type]


@pytest.mark.parametrize("text", SITE_VALUES["shifts"])
def test_every_shift_value_on_the_site_parses(text: str) -> None:
    shift = parse_shift(text)
    assert shift.number in (1, 2, 3)
    assert shift.has_window == (":" in text)
