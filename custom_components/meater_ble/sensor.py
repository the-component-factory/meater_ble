"""Sensor platform for the MEATER BLE integration."""

from collections.abc import Callable
from dataclasses import dataclass

from aiomeater_ble import MeaterProbe
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MeaterConfigEntry, MeaterCoordinator
from .entity import MeaterEntity

# The probe pushes its readings.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class MeaterSensorEntityDescription(SensorEntityDescription):
    """Describes a MEATER sensor."""

    value_fn: Callable[[MeaterProbe], float | int | None]


SENSORS: tuple[MeaterSensorEntityDescription, ...] = (
    MeaterSensorEntityDescription(
        key="tip_temperature",
        translation_key="tip_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda probe: probe.temperatures.tip if probe.temperatures else None,
    ),
    MeaterSensorEntityDescription(
        key="ambient_temperature",
        translation_key="ambient_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda probe: (
            probe.temperatures.ambient if probe.temperatures else None
        ),
    ),
    MeaterSensorEntityDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda probe: probe.battery,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeaterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the MEATER sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        MeaterSensor(coordinator, description) for description in SENSORS
    )


class MeaterSensor(MeaterEntity, SensorEntity):
    """A reading of a MEATER probe."""

    entity_description: MeaterSensorEntityDescription

    def __init__(
        self,
        coordinator: MeaterCoordinator,
        description: MeaterSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | int | None:
        """Return the reading."""
        return self.entity_description.value_fn(self.coordinator.probe)
