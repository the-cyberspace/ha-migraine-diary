"""Calendar: the episodes, for the calendar panel and the calendar card."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .diary import Episode
from .entity import DiaryEntity
from .manager import DiaryConfigEntry

PARALLEL_UPDATES = 0
_MINUTE = timedelta(minutes=1)

# Neutral titles: the calendar can be shared with other users, so it shows
# no notes, triggers or medication.
TITLES = {
    ("migraine", "en"): "Migraine",
    ("headache", "en"): "Headache",
    ("migraine", "nl"): "Migraine",
    ("headache", "nl"): "Hoofdpijn",
    ("migraine", "de"): "Migräne",
    ("headache", "de"): "Kopfschmerzen",
    ("migraine", "fr"): "Migraine",
    ("headache", "fr"): "Mal de tête",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DiaryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([DiaryCalendar(entry.runtime_data, "calendar")])


class DiaryCalendar(DiaryEntity, CalendarEntity):
    def _event(self, episode: Episode) -> CalendarEvent:
        lang = self.hass.config.language.split("-")[0]
        title = TITLES.get((episode.type, lang)) or TITLES[(episode.type, "en")]
        return CalendarEvent(
            start=episode.start,
            end=episode.end or max(dt_util.now(), episode.start) + _MINUTE,
            summary=title,
            uid=episode.id,
        )

    @property
    def event(self) -> CalendarEvent | None:
        episodes = self.manager.diary.episodes
        now = dt_util.now()
        current = self.manager.diary.active
        if current:
            return self._event(current)
        future = [e for e in episodes if e.start > now]
        return self._event(future[0]) if future else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        now = dt_util.now()
        return [
            self._event(e)
            for e in self.manager.diary.episodes
            if e.start < end_date and (e.end or now) > start_date
        ]
