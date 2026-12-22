"""Base entity of the Migraine diary integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util import slugify

from .const import DOMAIN, ENTITY_IDS, VERSION
from .manager import DiaryManager


class DiaryEntity(Entity):
    """An entity of one diary; it updates when the diary changes."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: DiaryManager, key: str) -> None:
        self.manager = manager
        self._attr_translation_key = key
        self._attr_unique_id = f"{manager.entry.entry_id}_{key}"
        # English entity ID, also in a Home Assistant set to another language;
        # Home Assistant adds _2 and so on if the ID is taken already.
        platform, suffix = ENTITY_IDS[key]
        prefix = slugify(manager.entry.title) or DOMAIN
        self.entity_id = f"{platform}.{prefix}_migraine_{suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, manager.entry.entry_id)},
            name=manager.entry.title,
            entry_type=DeviceEntryType.SERVICE,
            sw_version=VERSION,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.manager.async_listen(self.async_write_ha_state))
