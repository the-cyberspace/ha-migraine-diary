"""Keeps the diary of one config entry: storage, changes and updates."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_MEDS_10,
    CONF_MEDS_15,
    DOMAIN,
    EVENT_LOGGED,
    LIMIT_OTHER,
    LIMIT_SIMPLE,
    SIGNAL_UPDATED,
    STORAGE_VERSION,
)
from .diary import Diary, DiaryError, Episode, Intake

type DiaryConfigEntry = ConfigEntry[DiaryManager]


class DiaryManager:
    """The diary of one person, stored on the Home Assistant host only."""

    def __init__(self, hass: HomeAssistant, entry: DiaryConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.diary = Diary()
        # The diary is health data: it is kept in the config folder of
        # Home Assistant and never leaves it.
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}", private=True
        )
        self._unsubs: list[CALLBACK_TYPE] = []

    @property
    def signal(self) -> str:
        return SIGNAL_UPDATED.format(self.entry.entry_id)

    async def async_load(self) -> None:
        self.diary = Diary.from_dict(await self._store.async_load())
        self._unsubs.append(
            async_track_time_change(self.hass, self._tick, minute=0, second=10)
        )
        await self._close_stale()

    async def async_remove(self) -> None:
        await self._store.async_remove()

    @callback
    def async_unload(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    @callback
    def async_listen(self, update: Callable[[], None]) -> CALLBACK_TYPE:
        return async_dispatcher_connect(self.hass, self.signal, update)

    async def _tick(self, now: datetime) -> None:
        # Hourly: the days and windows move on, and stale episodes close.
        await self._close_stale()
        async_dispatcher_send(self.hass, self.signal)

    async def _close_stale(self) -> None:
        if self.diary.close_stale(dt_util.now()):
            await self._save("auto_closed")

    async def _save(self, action: str, episode: Episode | None = None) -> None:
        await self._store.async_save(self.diary.as_dict())
        async_dispatcher_send(self.hass, self.signal)
        # The event says what happened, never the content (no notes, no
        # medication names): automations can react without health details
        # ending up in the logbook.
        self.hass.bus.async_fire(
            EVENT_LOGGED,
            {
                "config_entry_id": self.entry.entry_id,
                "action": action,
                "episode_id": episode.id if episode else None,
            },
        )

    def _run[T](self, func: Callable[[], T]) -> T:
        try:
            return func()
        except DiaryError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=err.key
            ) from err

    # ----- what the actions, buttons and card call ---------------------------
    async def async_start(self, **fields: Any) -> Episode:
        episode = self._run(lambda: self.diary.start(_episode(fields)))
        await self._save("started", episode)
        return episode

    async def async_end(
        self, when: datetime | None = None, episode_id: str | None = None
    ) -> Episode:
        episode = self._run(lambda: self.diary.end(when or dt_util.now(), episode_id))
        await self._save("ended", episode)
        return episode

    async def async_add(self, **fields: Any) -> Episode:
        episode = self._run(lambda: self.diary.add(_episode(fields)))
        await self._save("added", episode)
        return episode

    async def async_update(self, episode_id: str, **fields: Any) -> Episode:
        episode = self._run(lambda: self.diary.update(episode_id, **fields))
        await self._save("updated", episode)
        return episode

    async def async_delete(self, episode_id: str) -> None:
        self._run(lambda: self.diary.delete(episode_id))
        await self._save("deleted")

    async def async_take(
        self, name: str, when: datetime | None = None, relief: str | None = None
    ) -> Intake:
        intake = Intake(
            name=name,
            time=when or dt_util.now(),
            limit=self.limit_for(name),
            relief=relief,
        )
        self.diary.take(intake)
        await self._save("medication", self.diary.active)
        return intake

    def limit_for(self, name: str) -> int:
        """The ICHD-3 class of a medication, from the options of the entry."""
        lower = name.strip().lower()
        for key, limit in ((CONF_MEDS_10, LIMIT_OTHER), (CONF_MEDS_15, LIMIT_SIMPLE)):
            if lower in (m.strip().lower() for m in self.entry.options.get(key, [])):
                return limit
        return 0

    def stats(self) -> dict[str, Any]:
        return self.diary.stats(dt_util.get_default_time_zone(), dt_util.now())


def _episode(fields: dict[str, Any]) -> Episode:
    data = {k: v for k, v in fields.items() if v is not None}
    data.setdefault("start", dt_util.now())
    return Episode(**data)
