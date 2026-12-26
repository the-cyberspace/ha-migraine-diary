"""The counting rules, without Home Assistant."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.migraine_diary.diary import Diary, DiaryError, Episode, Intake

TZ = ZoneInfo("Europe/Amsterdam")
NOW = datetime(2026, 12, 15, 11, 0, tzinfo=TZ)


def at(day: int, hour: int = 9) -> datetime:
    return datetime(2026, 12, day, hour, 0, tzinfo=TZ)


def test_days_of_an_episode_over_midnight() -> None:
    ep = Episode(start=at(1, 22), end=at(2, 3))
    assert [d.day for d in ep.days(TZ, NOW)] == [1, 2]
    open_ep = Episode(start=at(14, 20))
    assert [d.day for d in open_ep.days(TZ, NOW)] == [14, 15]


def test_counts_and_overuse_levels() -> None:
    diary = Diary()
    diary.add(Episode(start=at(1), end=at(1, 15), type="migraine", intensity="severe"))
    diary.add(Episode(start=at(3), end=at(3, 12), type="headache", intensity="mild"))
    stats = diary.stats(TZ, NOW)
    assert stats["headache_days"] == 2
    assert stats["migraine_days"] == 1
    assert stats["days_since"] == 12
    assert stats["overuse"] == "none"
    assert stats["average_hours_30d"] == 4.5

    # 8 days with a triptan: close to the limit of 10
    for day in range(1, 9):
        diary.take(Intake(name="Triptan A", time=at(day), limit=10))
    assert diary.stats(TZ, NOW)["overuse"] == "watch"
    diary.take(Intake(name="Triptan A", time=at(9), limit=10))
    diary.take(Intake(name="Triptan A", time=at(9, 18), limit=10))  # same day
    assert diary.stats(TZ, NOW)["medication_days_10"] == 9
    diary.take(Intake(name="Triptan A", time=at(10), limit=10))
    assert diary.stats(TZ, NOW)["overuse"] == "at_limit"


def test_simple_painkillers_and_combination() -> None:
    diary = Diary()
    for day in range(1, 13):
        diary.take(Intake(name="Painkiller B", time=at(day), limit=15))
    stats = diary.stats(TZ, NOW)
    assert stats["medication_days_15"] == 12
    assert stats["overuse"] == "none"
    diary.take(Intake(name="Painkiller B", time=at(13), limit=15))
    assert diary.stats(TZ, NOW)["overuse"] == "watch"
    # one triptan day: classes combined count from 10 days
    diary.take(Intake(name="Triptan A", time=at(14), limit=10))
    assert diary.stats(TZ, NOW)["overuse"] == "at_limit"


def test_uncounted_medication_and_old_days() -> None:
    diary = Diary()
    diary.take(Intake(name="Magnesium", time=at(2), limit=0))
    diary.take(Intake(name="Triptan A", time=NOW - timedelta(days=40), limit=10))
    stats = diary.stats(TZ, NOW)
    assert stats["medication_days"] == 0
    assert diary.day_map(TZ, NOW)[at(2).date()]["meds"] == ["Magnesium"]


def test_changes_and_errors() -> None:
    diary = Diary()
    ep = diary.start(Episode(start=at(15, 8)))
    with pytest.raises(DiaryError, match="already_active"):
        diary.start(Episode(start=at(15, 9)))
    with pytest.raises(DiaryError, match="end_before_start"):
        diary.end(at(15, 7))
    diary.update(ep.id, intensity="severe", triggers=["sleep"], id="other")
    assert ep.id != "other" and ep.intensity == "severe"
    diary.end(at(15, 10))
    with pytest.raises(DiaryError, match="no_active_episode"):
        diary.end(at(15, 11))
    with pytest.raises(DiaryError, match="end_before_start"):
        diary.update(ep.id, end=at(15, 6))
    with pytest.raises(DiaryError, match="end_before_start"):
        diary.add(Episode(start=at(2, 10), end=at(2, 9)))
    with pytest.raises(DiaryError, match="episode_not_found"):
        diary.delete("nope")
    assert Diary.from_dict(diary.as_dict()).as_dict() == diary.as_dict()
    diary.delete(ep.id)
    assert diary.episodes == []
    assert Diary.from_dict(None).episodes == []


def test_auto_close_and_triggers() -> None:
    diary = Diary()
    diary.start(Episode(start=NOW - timedelta(hours=80), triggers=["sleep", "stress"]))
    assert diary.close_stale(NOW) is not None
    assert diary.active is None
    assert diary.close_stale(NOW) is None
    diary.add(Episode(start=at(14), end=at(14, 12), triggers=["sleep"]))
    assert diary.trigger_counts(NOW - timedelta(days=90)) == {"sleep": 2, "stress": 1}


def test_headache_free_stretches_and_record() -> None:
    diary = Diary()
    assert diary.stats(TZ, NOW)["longest_free"] is None
    # headache on 1, 4 and 12 December: free stretches of 2 and 7 days; now (15th) 3 days
    for day in (1, 4, 12):
        diary.add(
            Episode(start=at(day), end=at(day, 12), type="headache", intensity="mild")
        )
    stats = diary.stats(TZ, NOW)
    assert stats["previous_longest_free"] == 7
    assert stats["longest_free"] == 7
    assert stats["days_since"] == 3
    # a week later without headache: the current stretch (10 days) is the record
    later = datetime(2026, 12, 22, 11, 0, tzinfo=TZ)
    stats = diary.stats(TZ, later)
    assert stats["days_since"] == 10
    assert stats["longest_free"] == 10
    assert stats["previous_longest_free"] == 7
    # an episode over midnight counts both days, so it does not create a free stretch
    diary.add(
        Episode(start=at(13, 22), end=at(14, 2), type="headache", intensity="mild")
    )
    stats = diary.stats(TZ, NOW)
    assert stats["days_since"] == 1
    assert stats["previous_longest_free"] == 7
