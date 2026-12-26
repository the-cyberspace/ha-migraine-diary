"""Setup, actions, entities, WebSocket commands and diagnostics."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.migraine_diary.const import DOMAIN
from custom_components.migraine_diary.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import NOW, setup_entry

E = "01JMIGRAINEDIARYTEST00000"


async def call(hass: HomeAssistant, service: str, **data: Any) -> Any:
    return await hass.services.async_call(
        DOMAIN,
        service,
        {"config_entry_id": E, **data},
        blocking=True,
        return_response=service in ("start_episode", "add_episode"),
    )


async def test_episode_flow(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOW)
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("binary_sensor.demo_migraine_episode_active").state == "off"
    assert hass.states.get("sensor.demo_migraine_medication_overuse").state == "none"

    res = await call(hass, "start_episode", type="migraine", intensity="moderate")
    assert hass.states.get("binary_sensor.demo_migraine_episode_active").state == "on"
    with pytest.raises(ServiceValidationError):
        await call(hass, "start_episode")
    await call(
        hass,
        "update_episode",
        episode_id=res["episode_id"],
        triggers=["sleep"],
        aura=True,
    )
    await call(hass, "log_medication", name="triptan a")
    await call(hass, "log_medication", name="Something else", relief="some")
    freezer.tick(timedelta(hours=3))
    await call(hass, "end_episode")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.demo_migraine_episode_active").state == "off"
    assert hass.states.get("sensor.demo_migraine_headache_days_30d").state == "1"
    assert hass.states.get("sensor.demo_migraine_days_30d").state == "1"
    med = hass.states.get("sensor.demo_migraine_medication_days_30d")
    assert med.state == "1" and med.attributes["limit_10_class"] == 1
    since = hass.states.get("sensor.demo_migraine_days_since_headache")
    assert since.state == "0"
    assert since.attributes["longest_free_days"] == 0
    assert since.attributes["new_record"] is False

    past = dt_util.now() - timedelta(days=3)
    added = await call(
        hass,
        "add_episode",
        start=past.replace(tzinfo=None),
        end=past + timedelta(hours=2),
        type="headache",
    )
    assert hass.states.get("sensor.demo_migraine_headache_days_30d").state == "2"
    await call(hass, "delete_episode", episode_id=added["episode_id"])
    assert hass.states.get("sensor.demo_migraine_headache_days_30d").state == "1"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "end_episode", {"config_entry_id": "nope"}, blocking=True
        )

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["episodes"] == 1 and diag["intakes"] == 2
    assert "Triptan" not in str(diag)

    assert await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError):
        await call(hass, "end_episode")
    await hass.config_entries.async_remove(entry.entry_id)


async def test_buttons_calendar_and_auto_close(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOW)
    await setup_entry(hass)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.demo_migraine_start_episode"},
        blocking=True,
    )
    cal = hass.states.get("calendar.demo_migraine_episodes")
    assert cal.state == "on" and cal.attributes["message"] == "Migraine"
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": "calendar.demo_migraine_episodes",
            "start_date_time": NOW - timedelta(days=1),
            "end_date_time": NOW + timedelta(days=1),
        },
        blocking=True,
        return_response=True,
    )
    assert len(events["calendar.demo_migraine_episodes"]["events"]) == 1
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.demo_migraine_end_episode"},
        blocking=True,
    )
    assert hass.states.get("calendar.demo_migraine_episodes").state == "off"

    # an episode left open closes after 72 hours
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.demo_migraine_start_episode"},
        blocking=True,
    )
    freezer.tick(timedelta(hours=73))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.demo_migraine_episode_active").state == "off"


async def test_websocket(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass)
    today = dt_util.now().date()
    await call(hass, "start_episode", triggers=["stress"])
    await call(hass, "log_medication", name="Painkiller B")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/diaries"})
    res = await client.receive_json()
    assert res["result"]["diaries"][0]["medications"] == ["Triptan A", "Painkiller B"]
    await client.send_json_auto_id(
        {
            "type": f"{DOMAIN}/month",
            "entry_id": E,
            "year": today.year,
            "month": today.month,
        }
    )
    res = (await client.receive_json())["result"]
    assert res["active"]["triggers"] == ["stress"]
    assert res["days"][today.isoformat()]["meds"] == ["Painkiller B"]
    assert res["triggers"] == {"stress": 1}
    assert res["stats"]["medication_days_15"] == 1
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/month", "entry_id": "nope", "year": 2026, "month": 12}
    )
    assert (await client.receive_json())["error"]["code"] == "not_found"
    await call(hass, "end_episode")
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/month", "entry_id": E, "year": 2000, "month": 1}
    )
    res = (await client.receive_json())["result"]
    assert res["active"] is None and res["days"] == {}


async def test_websocket_needs_admin(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    await setup_entry(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/diaries"})
    assert (await client.receive_json())["error"]["code"] == "unauthorized"


async def test_card_resource(hass: HomeAssistant) -> None:
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "lovelace", {})
    entry = await setup_entry(hass)
    resources = hass.data["lovelace"].resources
    urls = [r["url"] for r in resources.async_items()]
    assert any(u.startswith("/migraine_diary/migraine-diary-card.js?v=") for u in urls)
    await hass.config_entries.async_unload(entry.entry_id)
    assert not [r for r in resources.async_items() if "migraine_diary" in r["url"]]


async def test_entity_ids_english_in_other_language(hass: HomeAssistant) -> None:
    """Entity IDs stay English when Home Assistant runs in another language."""
    hass.config.language = "nl"
    await setup_entry(hass)
    for entity_id in (
        "binary_sensor.demo_migraine_episode_active",
        "button.demo_migraine_start_episode",
        "button.demo_migraine_end_episode",
        "calendar.demo_migraine_episodes",
        "sensor.demo_migraine_headache_days_30d",
        "sensor.demo_migraine_days_30d",
        "sensor.demo_migraine_medication_days_30d",
        "sensor.demo_migraine_medication_overuse",
        "sensor.demo_migraine_days_since_headache",
        "sensor.demo_migraine_last_episode",
    ):
        assert hass.states.get(entity_id) is not None, entity_id
