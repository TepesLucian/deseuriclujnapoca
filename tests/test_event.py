"""Schedule change detection: bus event, event entity, persistence across restarts."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.deseuri_cluj.api import SEARCH_URL
from custom_components.deseuri_cluj.const import (
    DOMAIN,
    EVENT_SCHEDULE_CHANGED,
    DEFAULT_UPDATE_INTERVAL,
)

from .conftest import FakeSite, row

TZ = ZoneInfo("Europe/Bucharest")
EVENT_ENTITY = "event.str_test_cs_schedule_change"
STORE_KEY = f"{DOMAIN}.{{}}"
AddEntry = Callable[..., Awaitable[MockConfigEntry]]


@pytest.fixture
def fake(aioclient_mock) -> FakeSite:
    site = FakeSite([row(street="Str. Test", glass="Miercuri 1-3")])
    aioclient_mock.post(SEARCH_URL, side_effect=site.handle)
    return site


@pytest.fixture
def changed_events(hass: HomeAssistant) -> list[Any]:
    return async_capture_events(hass, EVENT_SCHEDULE_CHANGED)


async def refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_first_setup_fires_nothing(
    hass: HomeAssistant, fake: FakeSite, add_entry: AddEntry, changed_events, hass_storage
) -> None:
    entry = await add_entry("Str. Test", "CS", 0)
    assert changed_events == []
    assert hass.states.get(EVENT_ENTITY).state == STATE_UNKNOWN
    # The schedule is remembered for next time.
    assert hass_storage[STORE_KEY.format(entry.entry_id)]["data"]["row"]["glass_days"] == (
        "Miercuri 1-3"
    )


async def test_unchanged_schedule_fires_nothing(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    changed_events,
    freezer: FrozenDateTimeFactory,
) -> None:
    await add_entry("Str. Test", "CS", 0)
    await refresh(hass, freezer)
    await refresh(hass, freezer)
    assert changed_events == []
    assert hass.states.get(EVENT_ENTITY).state == STATE_UNKNOWN


async def test_change_fires_bus_event_and_entity(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    changed_events,
    freezer: FrozenDateTimeFactory,
    hass_storage,
) -> None:
    freezer.move_to(datetime(2026, 12, 3, 12, 0, tzinfo=TZ))
    entry = await add_entry("Str. Test", "CS", 0)

    fake.rows = [row(street="Str. Test", glass="Joi 2-4")]
    await refresh(hass, freezer)

    expected = {
        "street": "Str. Test",
        "client_type": "CS",
        "changes": {"glass_days": {"old": "Miercuri 1-3", "new": "Joi 2-4"}},
        "streams": ["glass"],
        "summary": "Glass: Miercuri 1-3 → Joi 2-4",
    }
    [event] = changed_events
    assert event.data == {"config_entry_id": entry.entry_id, **expected}

    state = hass.states.get(EVENT_ENTITY)
    assert datetime.fromisoformat(state.state) == datetime(
        2026, 12, 3, 12, 0, tzinfo=TZ
    ) + DEFAULT_UPDATE_INTERVAL + timedelta(seconds=1)
    assert state.attributes["event_type"] == "schedule_changed"
    assert state.attributes["event_types"] == ["schedule_changed"]
    for key, value in expected.items():
        assert state.attributes[key] == value

    # The calendars follow the new schedule.
    assert entry.runtime_data.data.glass_days == "Joi 2-4"
    assert hass_storage[STORE_KEY.format(entry.entry_id)]["data"]["row"]["glass_days"] == "Joi 2-4"

    # Fires once per change, not on every refresh.
    await refresh(hass, freezer)
    assert len(changed_events) == 1

    # A second change fires again.
    fake.rows = [row(street="Str. Test", glass="Joi 2-4", residual="Luni")]
    await refresh(hass, freezer)
    assert len(changed_events) == 2
    assert changed_events[1].data["changes"] == {"residual_days": {"old": "Joi", "new": "Luni"}}
    assert hass.states.get(EVENT_ENTITY).attributes["streams"] == ["residual"]


async def test_romanian_summary(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    changed_events,
    freezer: FrozenDateTimeFactory,
) -> None:
    hass.config.language = "ro"
    await add_entry("Str. Test", "CS", 0)
    fake.rows = [row(street="Str. Test", glass="")]
    await refresh(hass, freezer)
    assert changed_events[0].data["summary"] == "Sticlă: Miercuri 1-3 → (nimic)"
    assert hass.states.get("event.str_test_cs_schimbare_program").attributes["summary"] == (
        "Sticlă: Miercuri 1-3 → (nimic)"
    )


async def test_hungarian_summary(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    changed_events,
    freezer: FrozenDateTimeFactory,
) -> None:
    hass.config.language = "hu"
    await add_entry("Str. Test", "CS", 0)
    fake.rows = [row(street="Str. Test", glass="")]
    await refresh(hass, freezer)
    assert changed_events[0].data["summary"] == "Üveg: Miercuri 1-3 → (nincs)"
    assert hass.states.get(
        "event.str_test_cs_szallitasi_rend_valtozasa"
    ).attributes["summary"] == "Üveg: Miercuri 1-3 → (nincs)"


async def test_outage_is_not_a_change(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    changed_events,
    freezer: FrozenDateTimeFactory,
) -> None:
    await add_entry("Str. Test", "CS", 0)
    fake.exc = TimeoutError()
    await refresh(hass, freezer)
    assert hass.states.get(EVENT_ENTITY).state == STATE_UNKNOWN
    fake.exc = None
    await refresh(hass, freezer)
    assert changed_events == []
    assert hass.states.get(EVENT_ENTITY).state == STATE_UNKNOWN


async def test_change_while_home_assistant_was_off(
    hass: HomeAssistant, fake: FakeSite, add_entry: AddEntry, changed_events, hass_storage
) -> None:
    """The last schedule is saved, so a change made during a restart is still noticed."""
    entry = await add_entry("Str. Test", "CS", 0)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    fake.rows = [row(street="Str. Test", glass="Vineri")]
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    [event] = changed_events
    assert event.data["changes"] == {"glass_days": {"old": "Miercuri 1-3", "new": "Vineri"}}
    state = hass.states.get(EVENT_ENTITY)
    assert state.attributes["event_type"] == "schedule_changed"
    assert state.attributes["summary"] == "Glass: Miercuri 1-3 → Vineri"


async def test_saved_schedule_from_before_restart(
    hass: HomeAssistant, fake: FakeSite, add_entry: AddEntry, changed_events, hass_storage
) -> None:
    """Simulates a real restart: only the storage file survives."""
    entry_id = "restart_test"
    hass_storage[STORE_KEY.format(entry_id)] = {
        "version": 1,
        "key": STORE_KEY.format(entry_id),
        "data": {"row": {**row(street="Str. Test", residual="Marti").__dict__}},
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=entry_id,
        title="Str. Test (CS)",
        unique_id="CS|Str. Test|0",
        data={"street": "Str. Test", "client_type": "CS", "variant": 0},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    [event] = changed_events
    assert event.data["changes"] == {"residual_days": {"old": "Marti", "new": "Joi"}}


@pytest.mark.parametrize(
    "saved",
    [{"row": {"street": "only one field"}}, {"something": "else"}, {"row": None}],
)
async def test_unreadable_saved_schedule_is_ignored(
    hass: HomeAssistant,
    fake: FakeSite,
    changed_events,
    hass_storage,
    caplog,
    saved: dict[str, Any],
) -> None:
    entry_id = "bad_store"
    hass_storage[STORE_KEY.format(entry_id)] = {
        "version": 1,
        "key": STORE_KEY.format(entry_id),
        "data": saved,
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=entry_id,
        title="Str. Test (CS)",
        unique_id="CS|Str. Test|0",
        data={"street": "Str. Test", "client_type": "CS", "variant": 0},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.data.glass_days == "Miercuri 1-3"
    assert changed_events == []
    assert "ignoring the saved schedule in .storage/deseuri_cluj.bad_store" in caplog.text
    # It is overwritten with the current schedule.
    assert hass_storage[STORE_KEY.format(entry_id)]["data"]["row"]["street"] == "Str. Test"


async def test_removing_entry_deletes_saved_schedule(
    hass: HomeAssistant, fake: FakeSite, add_entry: AddEntry, hass_storage
) -> None:
    entry = await add_entry("Str. Test", "CS", 0)
    key = STORE_KEY.format(entry.entry_id)
    assert key in hass_storage
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


async def test_event_entity_belongs_to_street_device(
    hass: HomeAssistant, fake: FakeSite, add_entry: AddEntry
) -> None:
    entry = await add_entry("Str. Test", "CS", 0)
    ent = er.async_get(hass).async_get(EVENT_ENTITY)
    assert ent.unique_id == "CS|Str. Test|0|schedule_change"
    device = dr.async_get(hass).async_get(ent.device_id)
    assert device.identifiers == {(DOMAIN, entry.unique_id)}
    calendars = [
        e
        for e in er.async_entries_for_device(er.async_get(hass), device.id)
        if e.domain == "calendar"
    ]
    assert len(calendars) == 4


# --- the automations from the README ----------------------------------------------

README_STATE_AUTOMATION = {
    "alias": "Bins: schedule changed",
    "triggers": [
        {
            "trigger": "state",
            "entity_id": EVENT_ENTITY,
            "not_from": "unavailable",
        }
    ],
    "conditions": [
        {
            "condition": "template",
            "value_template": (
                "{{ trigger.from_state is not none"
                " and trigger.to_state.state not in ['unavailable', 'unknown'] }}"
            ),
        }
    ],
    "actions": [
        {
            "action": "test.notify",
            "data": {"message": "{{ trigger.to_state.attributes.summary }}"},
        }
    ],
}

README_EVENT_AUTOMATION = {
    "alias": "Bins: any schedule changed",
    "triggers": [{"trigger": "event", "event_type": "deseuri_cluj_schedule_changed"}],
    "conditions": [
        {"condition": "template", "value_template": "{{ 'glass' in trigger.event.data.streams }}"}
    ],
    "actions": [
        {
            "action": "test.notify",
            "data": {
                "title": "Schedule changed: {{ trigger.event.data.street }}",
                "message": "{{ trigger.event.data.summary }}",
            },
        }
    ],
}


async def _setup_automations(hass: HomeAssistant) -> list[Any]:
    calls = async_mock_service(hass, "test", "notify")
    assert await async_setup_component(
        hass, "automation", {"automation": [README_STATE_AUTOMATION, README_EVENT_AUTOMATION]}
    )
    await hass.async_block_till_done()
    return calls


async def test_readme_automations(
    hass: HomeAssistant,
    fake: FakeSite,
    add_entry: AddEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    calls = await _setup_automations(hass)
    entry = await add_entry("Str. Test", "CS", 0)
    assert calls == []  # adding the street notifies nothing

    # Outage and recovery before any change: nothing.
    fake.exc = TimeoutError()
    await refresh(hass, freezer)
    fake.exc = None
    await refresh(hass, freezer)
    assert calls == []

    # First change ever (entity goes from "unknown"): both automations fire.
    fake.rows = [row(street="Str. Test", glass="Joi 2-4")]
    await refresh(hass, freezer)
    assert sorted(c.data["message"] for c in calls) == ["Glass: Miercuri 1-3 → Joi 2-4"] * 2
    assert {c.data.get("title") for c in calls} == {None, "Schedule changed: Str. Test"}

    # Outage and recovery after a change: nothing new.
    fake.exc = TimeoutError()
    await refresh(hass, freezer)
    fake.exc = None
    await refresh(hass, freezer)
    assert len(calls) == 2

    # Restart (unload + setup) without a change: nothing new.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(calls) == 2

    # A change that doesn't touch glass: only the state-trigger automation fires.
    fake.rows = [row(street="Str. Test", glass="Joi 2-4", residual="Luni")]
    await refresh(hass, freezer)
    assert len(calls) == 3
    assert calls[-1].data["message"] == "Residual waste: Joi → Luni"
