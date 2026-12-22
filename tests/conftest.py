"""Shared fixtures. All diary data in the tests is made up."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.migraine_diary.const import (
    CONF_MEDS_10,
    CONF_MEDS_15,
    CONF_NAME,
    CONF_TRIGGERS,
    DOMAIN,
)

TZ = "Europe/Amsterdam"
# Tuesday 15 December 2026, 11:00 in Amsterdam.
NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> Generator[None]:
    yield


@pytest.fixture(autouse=True)
async def _time_zone(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone(TZ)


def entry_for() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Demo",
        unique_id="demo",
        data={CONF_NAME: "Demo"},
        options={
            CONF_MEDS_10: ["Triptan A"],
            CONF_MEDS_15: ["Painkiller B"],
            CONF_TRIGGERS: ["sleep", "stress"],
        },
        entry_id="01JMIGRAINEDIARYTEST00000",
    )


async def setup_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = entry_for()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
