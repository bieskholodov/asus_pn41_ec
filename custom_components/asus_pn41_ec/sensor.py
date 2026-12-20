"""Sensor platform for ASUS PN41 EC & Thermal Monitor."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import REVOLUTIONS_PER_MINUTE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AsusPn41Coordinator


@dataclass(frozen=True)
class AsusPn41SensorEntityDescription(SensorEntityDescription):
    """Describes ASUS PN41 sensor entity."""

    data_key: str = ""


SENSORS: tuple[AsusPn41SensorEntityDescription, ...] = (
    AsusPn41SensorEntityDescription(
        key="fan_rpm",
        translation_key="fan_rpm",
        data_key="fan_rpm",
        native_unit_of_measurement=REVOLUTIONS_PER_MINUTE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
    ),
    AsusPn41SensorEntityDescription(
        key="cpu_pkg",
        translation_key="cpu_pkg",
        data_key="cpu_pkg",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:cpu-64-bit",
    ),
    AsusPn41SensorEntityDescription(
        key="hwmon0_temp1",
        translation_key="hwmon0_temp1",
        data_key="hwmon0_temp1",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer",
    ),
    AsusPn41SensorEntityDescription(
        key="ec_temp",
        translation_key="ec_temp",
        data_key="ec_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer",
    ),
    AsusPn41SensorEntityDescription(
        key="core_0",
        translation_key="core_0",
        data_key="core_0",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    AsusPn41SensorEntityDescription(
        key="core_1",
        translation_key="core_1",
        data_key="core_1",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    AsusPn41SensorEntityDescription(
        key="core_2",
        translation_key="core_2",
        data_key="core_2",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    AsusPn41SensorEntityDescription(
        key="core_3",
        translation_key="core_3",
        data_key="core_3",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ASUS PN41 sensors based on a config entry."""
    coordinator: AsusPn41Coordinator = hass.data[DOMAIN][entry.entry_id]

    entities = [
        AsusPn41Sensor(coordinator, entry, description)
        for description in SENSORS
    ]
    async_add_entities(entities)


class AsusPn41Sensor(CoordinatorEntity[AsusPn41Coordinator], SensorEntity):
    """Representation of an ASUS PN41 sensor."""

    entity_description: AsusPn41SensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: AsusPn41Coordinator,
        entry: ConfigEntry,
        description: AsusPn41SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="ASUS Mini PC PN41",
            manufacturer="ASUS",
            model="Mini PC PN41 (N5105)",
        )

    @property
    def native_value(self) -> Any:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self.entity_description.data_key)

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        return (
            super().available
            and self.coordinator.data is not None
            and self.coordinator.data.get(self.entity_description.data_key) is not None
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose per-core temperatures as attributes on the main CPU sensor."""
        if self.entity_description.key != "cpu_pkg" or not self.coordinator.data:
            return None
        return {
            k: self.coordinator.data[k]
            for k in ("core_0", "core_1", "core_2", "core_3")
            if k in self.coordinator.data
        }
