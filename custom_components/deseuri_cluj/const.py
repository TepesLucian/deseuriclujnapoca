"""Constants for the Deșeuri Cluj-Napoca integration."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from enum import StrEnum
from typing import Any

DOMAIN = "deseuri_cluj"
TIME_ZONE = "Europe/Bucharest"
SITE_URL = "https://e-primariaclujnapoca.ro/deseuri/"
ISSUES_URL = "https://github.com/TepesLucian/deseuriclujnapoca/issues"

CONF_STREET = "street"
CONF_CLIENT_TYPE = "client_type"
CONF_VARIANT = "variant"

# Options: how often to fetch the schedule from the site, in hours.
CONF_UPDATE_INTERVAL = "update_interval_hours"
DEFAULT_UPDATE_INTERVAL_HOURS = 24
MIN_UPDATE_INTERVAL_HOURS = 1
MAX_UPDATE_INTERVAL_HOURS = 168  # one week
DEFAULT_UPDATE_INTERVAL = timedelta(hours=DEFAULT_UPDATE_INTERVAL_HOURS)

# Fired on the event bus when a street's schedule changes.
EVENT_SCHEDULE_CHANGED = f"{DOMAIN}_schedule_changed"
# Event type of the "Schedule change" event entity.
EVENT_TYPE_SCHEDULE_CHANGED = "schedule_changed"

CLIENT_TYPE_HOUSE = "CS"
CLIENT_TYPE_BLOCK = "AP"


class Stream(StrEnum):
    """A waste stream, each shown as its own calendar."""

    RESIDUAL = "residual"
    PAPER = "paper"
    PLASTIC = "plastic"
    GLASS = "glass"


# Event titles. The calendar entity names are translated by Home Assistant,
# but event titles are plain strings, so we pick them by the HA language.
EVENT_TITLES: dict[str, dict[Stream, str]] = {
    "ro": {
        Stream.RESIDUAL: "Deșeu rezidual",
        Stream.PAPER: "Hârtie și carton",
        Stream.PLASTIC: "Plastic și metal",
        Stream.GLASS: "Sticlă",
    },
    "en": {
        Stream.RESIDUAL: "Residual waste",
        Stream.PAPER: "Paper and cardboard",
        Stream.PLASTIC: "Plastic and metal",
        Stream.GLASS: "Glass",
    },
    "hu": {
        Stream.RESIDUAL: "Vegyes hulladék",
        Stream.PAPER: "Papír és karton",
        Stream.PLASTIC: "Műanyag és fém",
        Stream.GLASS: "Üveg",
    },
}

CLIENT_TYPE_LABELS: dict[str, dict[str, str]] = {
    "ro": {CLIENT_TYPE_HOUSE: "case", CLIENT_TYPE_BLOCK: "blocuri"},
    "en": {CLIENT_TYPE_HOUSE: "houses", CLIENT_TYPE_BLOCK: "apartment blocks"},
    "hu": {CLIENT_TYPE_HOUSE: "házak", CLIENT_TYPE_BLOCK: "tömbházak"},
}


def update_interval(options: Mapping[str, Any]) -> timedelta:
    """The fetch interval set in the entry's options (default: one day)."""
    hours = options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL_HOURS)
    try:
        hours = int(hours)
    except (TypeError, ValueError):
        hours = DEFAULT_UPDATE_INTERVAL_HOURS
    hours = min(max(hours, MIN_UPDATE_INTERVAL_HOURS), MAX_UPDATE_INTERVAL_HOURS)
    return timedelta(hours=hours)


# Languages with their own strings; any other HA language falls back to English.
LANGUAGES = ("en", "ro", "hu")


def lang(language: str | None) -> str:
    """Pick "ro", "hu" or "en" from the HA language setting."""
    code = (language or "").lower()[:2]
    return code if code in LANGUAGES else "en"
