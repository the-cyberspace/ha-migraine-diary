"""Buttons: start and end an episode with one tap (also from a watch or widget)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DiaryEntity
from .manager import DiaryConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DiaryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    manager = entry.runtime_data
    async_add_entities([StartButton(manager, "start"), EndButton(manager, "end")])


class StartButton(DiaryEntity, ButtonEntity):
    async def async_press(self) -> None:
        await self.manager.async_start()


class EndButton(DiaryEntity, ButtonEntity):
    async def async_press(self) -> None:
        await self.manager.async_end()
