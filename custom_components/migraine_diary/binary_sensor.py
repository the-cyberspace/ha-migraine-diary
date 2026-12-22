"""Binary sensor: is an episode going on right now."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DiaryEntity
from .manager import DiaryConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DiaryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([ActiveEpisode(entry.runtime_data, "active")])


class ActiveEpisode(DiaryEntity, BinarySensorEntity):
    """On while an episode is open."""

    @property
    def is_on(self) -> bool:
        return self.manager.diary.active is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        episode = self.manager.diary.active
        return {"started": episode.start.isoformat() if episode else None}
