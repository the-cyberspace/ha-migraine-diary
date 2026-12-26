"""Sensors: counts over the last 30 days, never the diary content."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import OVERUSE_LEVELS
from .entity import DiaryEntity
from .manager import DiaryConfigEntry, DiaryManager

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class DiarySensorDescription(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]
    attrs: Callable[[dict[str, Any]], dict[str, Any]] | None = None


DAYS = "d"
SENSORS: tuple[DiarySensorDescription, ...] = (
    DiarySensorDescription(
        key="headache_days",
        native_unit_of_measurement=DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda s: s["headache_days"],
        attrs=lambda s: {"this_month": s["headache_days_month"]},
    ),
    DiarySensorDescription(
        key="migraine_days",
        native_unit_of_measurement=DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda s: s["migraine_days"],
        attrs=lambda s: {"this_month": s["migraine_days_month"]},
    ),
    DiarySensorDescription(
        key="medication_days",
        native_unit_of_measurement=DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda s: s["medication_days"],
        attrs=lambda s: {
            "limit_10_class": s["medication_days_10"],
            "limit_15_class": s["medication_days_15"],
        },
    ),
    DiarySensorDescription(
        key="overuse",
        device_class=SensorDeviceClass.ENUM,
        options=OVERUSE_LEVELS,
        value=lambda s: s["overuse"],
    ),
    DiarySensorDescription(
        key="days_since",
        native_unit_of_measurement=UnitOfTime.DAYS,
        value=lambda s: s["days_since"],
        attrs=lambda s: {
            "longest_free_days": s["longest_free"],
            "new_record": bool(
                s["days_since"]
                and s["previous_longest_free"] is not None
                and s["days_since"] > s["previous_longest_free"] >= 2
            ),
        },
    ),
    DiarySensorDescription(
        key="last_episode",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda s: s["last_start"],
    ),
    DiarySensorDescription(
        key="average_duration",
        native_unit_of_measurement=UnitOfTime.HOURS,
        device_class=SensorDeviceClass.DURATION,
        suggested_display_precision=1,
        value=lambda s: s["average_hours_30d"],
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DiaryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(DiarySensor(entry.runtime_data, d) for d in SENSORS)


class DiarySensor(DiaryEntity, SensorEntity):
    entity_description: DiarySensorDescription

    def __init__(
        self, manager: DiaryManager, description: DiarySensorDescription
    ) -> None:
        super().__init__(manager, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | float | str | datetime | None:
        value: int | float | str | datetime | None = self.entity_description.value(
            self.manager.stats()
        )
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs is None:
            return None
        return self.entity_description.attrs(self.manager.stats())
