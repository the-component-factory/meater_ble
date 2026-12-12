"""Base entity for the MEATER BLE integration."""

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MeaterCoordinator


class MeaterEntity(CoordinatorEntity[MeaterCoordinator]):
    """Base class for MEATER entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MeaterCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        address = coordinator.probe.address
        self._attr_unique_id = f"{address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            connections={(CONNECTION_BLUETOOTH, address)},
            name=coordinator.config_entry.title,
            manufacturer="Apption Labs",
            serial_number=coordinator.probe.serial_number,
            sw_version=coordinator.probe.firmware_revision,
            hw_version=coordinator.probe.hardware_revision,
        )
