"""Actions of the Migraine diary integration."""

from __future__ import annotations

from typing import Any

import probatio as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN, EPISODE_TYPES, INTENSITIES, RELIEF
from .manager import DiaryManager

ATTR_ENTRY = "config_entry_id"
ATTR_EPISODE = "episode_id"

_ENTRY = {vol.Required(ATTR_ENTRY): cv.string}
_DETAILS = {
    vol.Optional("type"): vol.In(EPISODE_TYPES),
    vol.Optional("intensity"): vol.In(INTENSITIES),
    vol.Optional("aura"): cv.boolean,
    vol.Optional("triggers"): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("symptoms"): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("note"): vol.All(cv.string, vol.Length(max=1000)),
}

SCHEMAS: dict[str, vol.Schema] = {
    "start_episode": vol.Schema(
        {**_ENTRY, vol.Optional("start"): cv.datetime, **_DETAILS}
    ),
    "end_episode": vol.Schema(
        {
            **_ENTRY,
            vol.Optional("end"): cv.datetime,
            vol.Optional(ATTR_EPISODE): cv.string,
        }
    ),
    "add_episode": vol.Schema(
        {
            **_ENTRY,
            vol.Required("start"): cv.datetime,
            vol.Required("end"): cv.datetime,
            **_DETAILS,
        }
    ),
    "update_episode": vol.Schema(
        {
            **_ENTRY,
            vol.Required(ATTR_EPISODE): cv.string,
            vol.Optional("start"): cv.datetime,
            vol.Optional("end"): cv.datetime,
            **_DETAILS,
        }
    ),
    "delete_episode": vol.Schema({**_ENTRY, vol.Required(ATTR_EPISODE): cv.string}),
    "log_medication": vol.Schema(
        {
            **_ENTRY,
            vol.Required("name"): vol.All(cv.string, vol.Length(min=1, max=60)),
            vol.Optional("time"): cv.datetime,
            vol.Optional("relief"): vol.In(RELIEF),
        }
    ),
}


def manager_for(hass: HomeAssistant, entry_id: str) -> DiaryManager:
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_not_found"
        )
    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="entry_not_loaded"
        )
    manager: DiaryManager = entry.runtime_data
    return manager


def _aware(value: Any) -> Any:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=dt_util.get_default_time_zone())
    return value


async def _handle(call: ServiceCall) -> ServiceResponse:
    data = dict(call.data)
    manager = manager_for(call.hass, data.pop(ATTR_ENTRY))
    for key in ("start", "end", "time"):
        if key in data:
            data[key] = _aware(data[key])
    match call.service:
        case "start_episode":
            episode = await manager.async_start(**data)
        case "end_episode":
            episode = await manager.async_end(data.get("end"), data.get(ATTR_EPISODE))
        case "add_episode":
            episode = await manager.async_add(**data)
        case "update_episode":
            episode = await manager.async_update(data.pop(ATTR_EPISODE), **data)
        case "delete_episode":
            await manager.async_delete(data[ATTR_EPISODE])
            return None
        case _:  # log_medication
            await manager.async_take(data["name"], data.get("time"), data.get("relief"))
            return None
    if call.return_response:
        return {"episode_id": episode.id}
    return None


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions once."""
    for name, schema in SCHEMAS.items():
        returns = name in (
            "start_episode",
            "add_episode",
            "end_episode",
            "update_episode",
        )
        hass.services.async_register(
            DOMAIN,
            name,
            _handle,
            schema=schema,
            supports_response=SupportsResponse.OPTIONAL
            if returns
            else SupportsResponse.NONE,
        )
