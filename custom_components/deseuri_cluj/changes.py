"""Detect and describe changes between two schedule rows (no Home Assistant imports)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .api import ScheduleRow
from .const import Stream

# Schedule fields that matter, and the waste streams each one affects.
FIELD_STREAMS: dict[str, tuple[Stream, ...]] = {
    "residual_days": (Stream.RESIDUAL,),
    "residual_shift": (Stream.RESIDUAL,),
    "paper_days": (Stream.PAPER,),
    "plastic_days": (Stream.PLASTIC,),
    "glass_days": (Stream.GLASS,),
    "recycling_shift": (Stream.PAPER, Stream.PLASTIC, Stream.GLASS),
}

FIELD_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "residual_days": "Residual waste",
        "residual_shift": "Residual waste hours",
        "paper_days": "Paper and cardboard",
        "plastic_days": "Plastic and metal",
        "glass_days": "Glass",
        "recycling_shift": "Recycling hours",
    },
    "ro": {
        "residual_days": "Deșeu rezidual",
        "residual_shift": "Interval deșeu rezidual",
        "paper_days": "Hârtie și carton",
        "plastic_days": "Plastic și metal",
        "glass_days": "Sticlă",
        "recycling_shift": "Interval reciclabile",
    },
    "hu": {
        "residual_days": "Vegyes hulladék",
        "residual_shift": "Vegyes hulladék időpontja",
        "paper_days": "Papír és karton",
        "plastic_days": "Műanyag és fém",
        "glass_days": "Üveg",
        "recycling_shift": "Szelektív hulladék időpontja",
    },
}

EMPTY = {"en": "(none)", "ro": "(nimic)", "hu": "(nincs)"}


@dataclass(frozen=True)
class ScheduleChange:
    """What changed in a street's schedule."""

    old: ScheduleRow
    new: ScheduleRow
    # field -> (old value, new value), in FIELD_STREAMS order
    fields: dict[str, tuple[str, str]] = field(default_factory=dict)

    @property
    def streams(self) -> list[Stream]:
        """Affected waste streams, in Stream order."""
        hit = {s for name in self.fields for s in FIELD_STREAMS[name]}
        return [s for s in Stream if s in hit]

    def summary(self, language: str) -> str:
        """One line per change, e.g. "Glass: Miercuri 1-3 → Joi 2-4"."""
        labels = FIELD_LABELS[language]
        empty = EMPTY[language]
        return "\n".join(
            f"{labels[name]}: {old or empty} → {new or empty}"
            for name, (old, new) in self.fields.items()
        )

    def as_event_data(self, language: str) -> dict[str, Any]:
        """Data for the bus event and the event entity's attributes."""
        return {
            "street": self.new.street,
            "client_type": self.new.client_type,
            "changes": {
                name: {"old": old, "new": new} for name, (old, new) in self.fields.items()
            },
            "streams": [s.value for s in self.streams],
            "summary": self.summary(language),
        }


def compare(old: ScheduleRow, new: ScheduleRow) -> ScheduleChange | None:
    """Return the change from `old` to `new`, or None if the schedule is the same."""
    fields = {
        name: (getattr(old, name), getattr(new, name))
        for name in FIELD_STREAMS
        if getattr(old, name) != getattr(new, name)
    }
    return ScheduleChange(old, new, fields) if fields else None
