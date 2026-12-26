"""The diary itself: episodes, medication intakes and the statistics.

Pure Python without Home Assistant, so the counting rules can be tested
on their own. Times are timezone-aware datetimes; days are local dates in
the time zone that the caller passes.
"""

from __future__ import annotations

import itertools
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from .const import (
    AUTO_CLOSE_HOURS,
    LIMIT_OTHER,
    LIMIT_SIMPLE,
    MAX_EPISODES,
    OVERUSE_LIMIT,
    OVERUSE_NONE,
    OVERUSE_WATCH,
    TYPE_MIGRAINE,
    WATCH_MARGIN,
    WINDOW_DAYS,
)


@dataclass
class Intake:
    """One intake of an acute medication."""

    name: str
    time: datetime
    limit: int  # 10 or 15 (ICHD-3 class), 0 = not counted
    relief: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "time": self.time.isoformat(),
            "limit": self.limit,
            "relief": self.relief,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Intake:
        return cls(
            name=str(data["name"]),
            time=datetime.fromisoformat(data["time"]),
            limit=int(data.get("limit", 0)),
            relief=data.get("relief"),
        )


@dataclass
class Episode:
    """One headache or migraine episode."""

    start: datetime
    type: str = TYPE_MIGRAINE
    intensity: str = "moderate"
    end: datetime | None = None
    aura: bool = False
    triggers: list[str] = field(default_factory=list)
    symptoms: list[str] = field(default_factory=list)
    note: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    @property
    def active(self) -> bool:
        return self.end is None

    def days(self, tz: tzinfo, now: datetime) -> list[date]:
        """The local days this episode touches (an open one runs until now)."""
        first = self.start.astimezone(tz).date()
        last = (self.end or now).astimezone(tz).date()
        if last < first:
            last = first
        return [first + timedelta(days=i) for i in range((last - first).days + 1)]

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["start"] = self.start.isoformat()
        data["end"] = self.end.isoformat() if self.end else None
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Episode:
        return cls(
            id=str(data["id"]),
            start=datetime.fromisoformat(data["start"]),
            end=datetime.fromisoformat(data["end"]) if data.get("end") else None,
            type=str(data.get("type", TYPE_MIGRAINE)),
            intensity=str(data.get("intensity", "moderate")),
            aura=bool(data.get("aura", False)),
            triggers=list(data.get("triggers", [])),
            symptoms=list(data.get("symptoms", [])),
            note=str(data.get("note", "")),
        )


class DiaryError(Exception):
    """A request the diary cannot carry out (translated by the caller)."""

    def __init__(self, key: str) -> None:
        super().__init__(key)
        self.key = key


@dataclass
class Diary:
    """All episodes and intakes of one person."""

    episodes: list[Episode] = field(default_factory=list)
    intakes: list[Intake] = field(default_factory=list)

    # ----- loading and saving -------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        return {
            "episodes": [e.as_dict() for e in self.episodes],
            "intakes": [i.as_dict() for i in self.intakes],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Diary:
        data = data or {}
        return cls(
            episodes=[Episode.from_dict(e) for e in data.get("episodes", [])],
            intakes=[Intake.from_dict(i) for i in data.get("intakes", [])],
        )

    # ----- changes ------------------------------------------------------------
    @property
    def active(self) -> Episode | None:
        return next((e for e in reversed(self.episodes) if e.active), None)

    def get(self, episode_id: str) -> Episode:
        for episode in self.episodes:
            if episode.id == episode_id:
                return episode
        raise DiaryError("episode_not_found")

    def start(self, episode: Episode) -> Episode:
        if self.active is not None:
            raise DiaryError("already_active")
        return self.add(episode)

    def add(self, episode: Episode) -> Episode:
        if episode.end is not None and episode.end < episode.start:
            raise DiaryError("end_before_start")
        self.episodes.append(episode)
        self.episodes.sort(key=lambda e: e.start)
        del self.episodes[:-MAX_EPISODES]
        return episode

    def end(self, when: datetime, episode_id: str | None = None) -> Episode:
        episode = self.get(episode_id) if episode_id else self.active
        if episode is None or episode.end is not None:
            raise DiaryError("no_active_episode")
        if when < episode.start:
            raise DiaryError("end_before_start")
        episode.end = when
        return episode

    def update(self, episode_id: str, **changes: Any) -> Episode:
        episode = self.get(episode_id)
        for key, value in changes.items():
            if value is not None and hasattr(episode, key) and key != "id":
                setattr(episode, key, value)
        if episode.end is not None and episode.end < episode.start:
            raise DiaryError("end_before_start")
        self.episodes.sort(key=lambda e: e.start)
        return episode

    def delete(self, episode_id: str) -> None:
        self.episodes.remove(self.get(episode_id))

    def take(self, intake: Intake) -> Intake:
        self.intakes.append(intake)
        self.intakes.sort(key=lambda i: i.time)
        del self.intakes[:-MAX_EPISODES]
        return intake

    def close_stale(self, now: datetime) -> Episode | None:
        """Close an episode that has been open for longer than the limit."""
        episode = self.active
        if episode and now - episode.start > timedelta(hours=AUTO_CLOSE_HOURS):
            episode.end = episode.start + timedelta(hours=AUTO_CLOSE_HOURS)
            return episode
        return None

    # ----- statistics ---------------------------------------------------------
    def day_map(self, tz: tzinfo, now: datetime) -> dict[date, dict[str, Any]]:
        """Per local day: worst type and intensity, and the medication."""
        order = {"mild": 1, "moderate": 2, "severe": 3}
        days: dict[date, dict[str, Any]] = {}
        for episode in self.episodes:
            for day in episode.days(tz, now):
                cur = days.setdefault(
                    day, {"migraine": False, "intensity": 0, "meds": [], "aura": False}
                )
                cur["migraine"] |= episode.type == TYPE_MIGRAINE
                cur["aura"] |= episode.aura
                cur["intensity"] = max(
                    cur["intensity"], order.get(episode.intensity, 2)
                )
        for intake in self.intakes:
            day = intake.time.astimezone(tz).date()
            cur = days.setdefault(
                day, {"migraine": False, "intensity": 0, "meds": [], "aura": False}
            )
            if intake.name not in cur["meds"]:
                cur["meds"].append(intake.name)
        return days

    def stats(self, tz: tzinfo, now: datetime) -> dict[str, Any]:
        """Counts over the last 30 days (today included) and this month."""
        today = now.astimezone(tz).date()
        since = today - timedelta(days=WINDOW_DAYS - 1)
        month = today.replace(day=1)
        days = self.day_map(tz, now)
        window = {d: v for d, v in days.items() if since <= d <= today}
        this_month = {d: v for d, v in days.items() if month <= d <= today}

        def headache(v: dict[str, Any]) -> bool:
            return bool(v["intensity"])

        med_days: dict[int, set[date]] = {LIMIT_OTHER: set(), LIMIT_SIMPLE: set()}
        for intake in self.intakes:
            day = intake.time.astimezone(tz).date()
            if since <= day <= today and intake.limit in med_days:
                med_days[intake.limit].add(day)
        other, simple = len(med_days[LIMIT_OTHER]), len(med_days[LIMIT_SIMPLE])
        combined = len(med_days[LIMIT_OTHER] | med_days[LIMIT_SIMPLE])

        # ICHD-3 8.2: >= 10 days for triptans and the like, >= 15 days for
        # simple painkillers, >= 10 days when classes are combined.
        if (
            other >= LIMIT_OTHER
            or simple >= LIMIT_SIMPLE
            or (other and simple and combined >= LIMIT_OTHER)
        ):
            level = OVERUSE_LIMIT
        elif (
            other >= LIMIT_OTHER - WATCH_MARGIN
            or simple >= LIMIT_SIMPLE - WATCH_MARGIN
            or (other and simple and combined >= LIMIT_OTHER - WATCH_MARGIN)
        ):
            level = OVERUSE_WATCH
        else:
            level = OVERUSE_NONE

        past = [e for e in self.episodes if e.start <= now]
        last = past[-1] if past else None
        last_day = max(
            (d for d, v in days.items() if headache(v) and d <= today), default=None
        )
        # Headache-free stretches: the free days between two headache days, and the
        # current stretch since the last one. The record never counts the days before
        # the first entry in the diary.
        hdays = sorted(d for d, v in days.items() if headache(v) and d <= today)
        gaps = [(b - a).days - 1 for a, b in itertools.pairwise(hdays)]
        previous_longest = max(gaps, default=0)
        current_free = (today - last_day).days if last_day else None
        done = [e for e in self.episodes if e.end is not None]
        durations = [(e.end - e.start).total_seconds() / 3600 for e in done if e.end]
        recent = [
            (e.end - e.start).total_seconds() / 3600
            for e in done
            if e.end and e.start.astimezone(tz).date() >= since
        ]
        return {
            "headache_days": sum(1 for v in window.values() if headache(v)),
            "migraine_days": sum(1 for v in window.values() if v["migraine"]),
            "headache_days_month": sum(1 for v in this_month.values() if headache(v)),
            "migraine_days_month": sum(1 for v in this_month.values() if v["migraine"]),
            "medication_days": combined,
            "medication_days_10": other,
            "medication_days_15": simple,
            "overuse": level,
            "last_start": last.start if last else None,
            "days_since": current_free,
            "longest_free": max(previous_longest, current_free or 0)
            if last_day
            else None,
            "previous_longest_free": previous_longest if last_day else None,
            "episodes_30d": sum(
                1
                for e in self.episodes
                if since <= e.start.astimezone(tz).date() <= today
            ),
            "average_hours_30d": round(sum(recent) / len(recent), 1)
            if recent
            else None,
            "average_hours": round(sum(durations) / len(durations), 1)
            if durations
            else None,
        }

    def trigger_counts(self, since: datetime) -> dict[str, int]:
        counts: dict[str, int] = {}
        for episode in self.episodes:
            if episode.start >= since:
                for trigger in episode.triggers:
                    counts[trigger] = counts.get(trigger, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
