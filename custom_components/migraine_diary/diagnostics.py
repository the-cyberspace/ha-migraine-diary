"""Diagnostics: counts and settings only, never the diary itself."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_MEDS_10, CONF_MEDS_15, CONF_TRIGGERS
from .manager import DiaryConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DiaryConfigEntry
) -> dict[str, Any]:
    """How many episodes and intakes there are; no names, dates or notes."""
    manager = entry.runtime_data
    stats = manager.stats()
    return {
        "options": {
            CONF_MEDS_10: len(entry.options.get(CONF_MEDS_10, [])),
            CONF_MEDS_15: len(entry.options.get(CONF_MEDS_15, [])),
            CONF_TRIGGERS: len(entry.options.get(CONF_TRIGGERS, [])),
        },
        "episodes": len(manager.diary.episodes),
        "intakes": len(manager.diary.intakes),
        "active": manager.diary.active is not None,
        "overuse": stats["overuse"],
    }
