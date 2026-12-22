"""Constants for the Migraine diary integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "migraine_diary"
VERSION: Final = "0.2.0"

CONF_NAME: Final = "name"
# Acute medication, split by the ICHD-3 counting rule for medication overuse:
# simple painkillers count from 15 days a month, the other acute classes
# (triptans, ergots, opioids, combination painkillers) from 10 days.
CONF_MEDS_10: Final = "medications_10_days"
CONF_MEDS_15: Final = "medications_15_days"
CONF_TRIGGERS: Final = "triggers"

DEFAULT_TRIGGERS: Final = [
    "sleep",
    "stress",
    "skipped_meal",
    "alcohol",
    "weather",
    "screen_time",
    "menstruation",
    "smell",
]

# Episode types and intensities.
TYPE_MIGRAINE: Final = "migraine"
TYPE_HEADACHE: Final = "headache"
EPISODE_TYPES: Final = [TYPE_MIGRAINE, TYPE_HEADACHE]
INTENSITIES: Final = ["mild", "moderate", "severe"]
RELIEF: Final = ["none", "some", "good", "pain_free"]

# ICHD-3 limits (days per month) for medication overuse.
LIMIT_SIMPLE: Final = 15
LIMIT_OTHER: Final = 10
# "Watch" starts this many days before a limit.
WATCH_MARGIN: Final = 2
WINDOW_DAYS: Final = 30

OVERUSE_NONE: Final = "none"
OVERUSE_WATCH: Final = "watch"
OVERUSE_LIMIT: Final = "at_limit"
OVERUSE_LEVELS: Final = [OVERUSE_NONE, OVERUSE_WATCH, OVERUSE_LIMIT]

# An episode left open is closed automatically after this many hours
# (status migrainosus lasts longer than 72 hours: the user can still edit it).
AUTO_CLOSE_HOURS: Final = 72

STORAGE_VERSION: Final = 1
MAX_EPISODES: Final = 5000

# English entity IDs whatever the language of the installation:
# <diary name>_migraine_<suffix>. The names shown in the UI still come from
# the translations. Key -> (platform, object ID suffix).
ENTITY_IDS: Final = {
    "active": ("binary_sensor", "episode_active"),
    "start": ("button", "start_episode"),
    "end": ("button", "end_episode"),
    "calendar": ("calendar", "episodes"),
    "headache_days": ("sensor", "headache_days_30d"),
    "migraine_days": ("sensor", "days_30d"),
    "medication_days": ("sensor", "medication_days_30d"),
    "overuse": ("sensor", "medication_overuse"),
    "days_since": ("sensor", "days_since_headache"),
    "last_episode": ("sensor", "last_episode"),
    "average_duration": ("sensor", "average_duration_30d"),
}

SIGNAL_UPDATED: Final = f"{DOMAIN}_updated_{{}}"
EVENT_LOGGED: Final = f"{DOMAIN}_logged"
