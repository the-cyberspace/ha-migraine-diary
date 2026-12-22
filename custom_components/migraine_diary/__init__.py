"""The Migraine diary integration: a private headache diary in Home Assistant."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .frontend import (
    async_add_card_resource,
    async_remove_card_resource,
    async_serve_card,
)
from .manager import DiaryConfigEntry, DiaryManager
from .services import async_setup_services
from .websocket import async_setup_websocket

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CALENDAR,
    Platform.SENSOR,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions, the WebSocket commands and the cards."""
    async_setup_services(hass)
    async_setup_websocket(hass)
    await async_serve_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DiaryConfigEntry) -> bool:
    """Load the diary of one person."""
    manager = DiaryManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager
    entry.async_on_unload(manager.async_unload)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_add_card_resource(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DiaryConfigEntry) -> bool:
    """Unload a diary; the last one also takes the card resource away."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    if not [
        other
        for other in hass.config_entries.async_loaded_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]:
        await async_remove_card_resource(hass)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: DiaryConfigEntry) -> None:
    """Removing the entry removes the diary file too."""
    await DiaryManager(hass, entry).async_remove()
