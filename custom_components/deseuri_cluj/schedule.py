"""Parse the collection-day and shift strings used by e-primariaclujnapoca.ro.

This module has no Home Assistant dependency so it can be unit tested on its own.

Day strings seen on the site (December 2026):
    "Luni" ... "Sambata"        one weekday, every week
    "Marti, Vineri"             several weekdays, every week
    "L-Mi-Vi", "Ma-J-S"         abbreviated weekdays joined by "-" (a list, not a range)
    "Zilnic L-D"                every day, Monday to Sunday
    "Miercuri 1-3"              1st and 3rd Wednesday of the month
    "Joi 2-4"                   2nd and 4th Thursday of the month

Shift strings:
    "1 / 06:00 - 18:00"         shift number and time window
    "3 / 22:00 - 06:00"         overnight window, ends the next morning
    "1 /"                       shift number only, no time window
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, time, timedelta
import re
import unicodedata

WEEKDAY_TOKENS: dict[str, int] = {
    "luni": 0,
    "l": 0,
    "marti": 1,
    "ma": 1,
    "miercuri": 2,
    "mi": 2,
    "joi": 3,
    "j": 3,
    "vineri": 4,
    "vi": 4,
    "v": 4,
    "sambata": 5,
    "s": 5,
    "sa": 5,
    "duminica": 6,
    "d": 6,
    "du": 6,
}

_WEEKS_SUFFIX = re.compile(r"^(?P<days>.*?)\s+(?P<weeks>[1-5](?:\s*-\s*[1-5])*)$")
_SHIFT = re.compile(
    # The shift number is only a number when followed by "/" or nothing at all,
    # so a bare "06:00 - 18:00" is not read as shift 0.
    r"^\s*(?:(?P<num>\d+)\s*(?:/|(?=\s*$)))?\s*"
    r"(?:(?P<sh>\d{1,2}):(?P<sm>\d{2})\s*-\s*(?P<eh>\d{1,2}):(?P<em>\d{2}))?\s*$"
)


def normalize(text: str) -> str:
    """Lower-case, strip diacritics and collapse whitespace."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.lower().split())


@dataclass(frozen=True)
class DayRule:
    """Which days a collection happens on."""

    weekdays: frozenset[int]
    # Nth occurrence of the weekday within the month (1-based). None = every week.
    occurrences: frozenset[int] | None = None

    def matches(self, day: date) -> bool:
        """Return True if a collection happens on this date."""
        if day.weekday() not in self.weekdays:
            return False
        if self.occurrences is None:
            return True
        return (day.day - 1) // 7 + 1 in self.occurrences

    def dates(self, start: date, end: date) -> Iterator[date]:
        """Yield matching dates in [start, end)."""
        day = start
        while day < end:
            if self.matches(day):
                yield day
            day += timedelta(days=1)


def _weekday(token: str, original: str) -> int:
    try:
        return WEEKDAY_TOKENS[token]
    except KeyError:
        raise ValueError(f"Unknown weekday {token!r} in {original!r}") from None


def parse_days(text: str) -> DayRule | None:
    """Parse a collection-day string. Returns None when the string is empty."""
    norm = normalize(text)
    if not norm or norm in {"-", "--"}:
        return None

    if norm.startswith("zilnic"):
        rest = norm.removeprefix("zilnic").strip()
        if not rest:
            return DayRule(frozenset(range(7)))
        first, sep, last = rest.partition("-")
        if not sep:
            raise ValueError(f"Cannot parse day range in {text!r}")
        lo, hi = _weekday(first.strip(), text), _weekday(last.strip(), text)
        days = range(lo, hi + 1) if lo <= hi else [*range(lo, 7), *range(0, hi + 1)]
        return DayRule(frozenset(days))

    occurrences: frozenset[int] | None = None
    if match := _WEEKS_SUFFIX.match(norm):
        norm = match["days"]
        occurrences = frozenset(int(n) for n in re.findall(r"\d", match["weeks"]))

    tokens = [t for t in re.split(r"[\s,;/\-]+", norm) if t]
    if not tokens:
        raise ValueError(f"No weekdays in {text!r}")
    return DayRule(frozenset(_weekday(t, text) for t in tokens), occurrences)


@dataclass(frozen=True)
class Shift:
    """The shift / time window a collection happens in."""

    number: int | None
    start: time | None
    end: time | None

    @property
    def has_window(self) -> bool:
        return self.start is not None and self.end is not None

    @property
    def overnight(self) -> bool:
        return self.has_window and self.end <= self.start  # type: ignore[operator]


def parse_shift(text: str) -> Shift:
    """Parse a shift string. Unknown formats become an empty shift (all-day events)."""
    match = _SHIFT.match(text or "")
    if not match:
        return Shift(None, None, None)
    number = int(match["num"]) if match["num"] else None
    if match["sh"] is None:
        return Shift(number, None, None)
    start = time(int(match["sh"]) % 24, int(match["sm"]))
    end = time(int(match["eh"]) % 24, int(match["em"]))
    return Shift(number, start, end)
