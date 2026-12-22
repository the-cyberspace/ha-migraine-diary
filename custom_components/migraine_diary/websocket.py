"""WebSocket commands for the cards.

The diary is health data, so only administrators can read it; the entities
only carry counts. Nothing is sent anywhere else.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any

import probatio as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import CONF_MEDS_10, CONF_MEDS_15, CONF_TRIGGERS, DOMAIN, VERSION
from .manager import DiaryManager


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_diaries)
    websocket_api.async_register_command(hass, ws_month)


def _loaded(hass: HomeAssistant) -> list[Any]:
    return [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED
    ]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/diaries"})
@websocket_api.require_admin
@callback
def ws_diaries(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The diaries with their medication and trigger lists."""
    connection.send_result(
        msg["id"],
        {
            "version": VERSION,
            "diaries": [
                {
                    "entry_id": e.entry_id,
                    "title": e.title,
                    "medications": [
                        *e.options.get(CONF_MEDS_10, []),
                        *e.options.get(CONF_MEDS_15, []),
                    ],
                    "triggers": e.options.get(CONF_TRIGGERS, []),
                }
                for e in _loaded(hass)
            ],
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/month",
        vol.Required("entry_id"): str,
        vol.Required("year"): vol.All(int, vol.Range(min=2000, max=2100)),
        vol.Required("month"): vol.All(int, vol.Range(min=1, max=12)),
    }
)
@websocket_api.require_admin
@callback
def ws_month(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Days, episodes and intakes of one month, plus the current counts."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if (
        entry is None
        or entry.domain != DOMAIN
        or entry.state is not ConfigEntryState.LOADED
    ):
        connection.send_error(msg["id"], "not_found", "Diary not found")
        return
    manager: DiaryManager = entry.runtime_data
    tz = dt_util.get_default_time_zone()
    now = dt_util.now()
    first = date(msg["year"], msg["month"], 1)
    nxt = (first + timedelta(days=32)).replace(day=1)
    start = datetime.combine(first, time(), tz)
    stop = datetime.combine(nxt, time(), tz)
    days = {
        d.isoformat(): v
        for d, v in manager.diary.day_map(tz, now).items()
        if first <= d < nxt
    }
    episodes = [
        e.as_dict()
        for e in manager.diary.episodes
        if e.start < stop and (e.end or now) >= start
    ]
    intakes = [i.as_dict() for i in manager.diary.intakes if start <= i.time < stop]
    stats = manager.stats()
    stats["last_start"] = (
        stats["last_start"].isoformat() if stats["last_start"] else None
    )
    active = manager.diary.active
    connection.send_result(
        msg["id"],
        {
            "days": days,
            "episodes": episodes,
            "intakes": intakes,
            "stats": stats,
            "active": active.as_dict() if active else None,
            "triggers": manager.diary.trigger_counts(now - timedelta(days=90)),
        },
    )
