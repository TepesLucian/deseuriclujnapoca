"""Comparing schedules (no Home Assistant needed)."""

from __future__ import annotations

from custom_components.deseuri_cluj.changes import FIELD_LABELS, FIELD_STREAMS, compare
from custom_components.deseuri_cluj.const import Stream

from .conftest import row


def test_same_schedule() -> None:
    assert compare(row(), row()) is None


def test_one_day_changed() -> None:
    change = compare(row(glass="Miercuri 1-3"), row(glass="Joi 2-4"))
    assert change is not None
    assert change.fields == {"glass_days": ("Miercuri 1-3", "Joi 2-4")}
    assert change.streams == [Stream.GLASS]
    assert change.summary("en") == "Glass: Miercuri 1-3 → Joi 2-4"
    assert change.summary("ro") == "Sticlă: Miercuri 1-3 → Joi 2-4"
    assert change.summary("hu") == "Üveg: Miercuri 1-3 → Joi 2-4"


def test_recycling_shift_affects_three_streams() -> None:
    change = compare(
        row(recycling_shift="1 / 06:00 - 18:00"), row(recycling_shift="3 / 22:00 - 06:00")
    )
    assert change.streams == [Stream.PAPER, Stream.PLASTIC, Stream.GLASS]
    assert change.summary("en") == "Recycling hours: 1 / 06:00 - 18:00 → 3 / 22:00 - 06:00"


def test_several_changes_in_a_fixed_order() -> None:
    change = compare(
        row(residual="Joi", plastic="Luni", residual_shift="1 /"),
        row(residual="Vineri", plastic="Marti", residual_shift="3 /"),
    )
    assert list(change.fields) == ["residual_days", "residual_shift", "plastic_days"]
    assert change.streams == [Stream.RESIDUAL, Stream.PLASTIC]
    assert change.summary("en") == (
        "Residual waste: Joi → Vineri\n"
        "Residual waste hours: 1 / → 3 /\n"
        "Plastic and metal: Luni → Marti"
    )


def test_day_added_or_removed() -> None:
    added = compare(row(glass=""), row(glass="Vineri"))
    assert added.summary("en") == "Glass: (none) → Vineri"
    removed = compare(row(glass="Vineri"), row(glass=""))
    assert removed.summary("ro") == "Sticlă: Vineri → (nimic)"
    assert removed.summary("hu") == "Üveg: Vineri → (nincs)"


def test_event_data() -> None:
    change = compare(
        row(street="Str. Test", client_type="AP", paper="Marti"),
        row(street="Str. Test", client_type="AP", paper="Vineri"),
    )
    assert change.as_event_data("en") == {
        "street": "Str. Test",
        "client_type": "AP",
        "changes": {"paper_days": {"old": "Marti", "new": "Vineri"}},
        "streams": ["paper"],
        "summary": "Paper and cardboard: Marti → Vineri",
    }
    assert change.old.paper_days == "Marti"
    assert change.new.paper_days == "Vineri"


def test_every_field_is_labelled() -> None:
    for labels in FIELD_LABELS.values():
        assert set(labels) == set(FIELD_STREAMS)
