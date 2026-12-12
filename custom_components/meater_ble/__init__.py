"""The MEATER BLE integration."""

from aiomeater_ble import MeaterError, MeaterProbe
from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN
from .coordinator import MeaterConfigEntry, MeaterCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: MeaterConfigEntry) -> bool:
    """Set up a MEATER probe from a config entry."""
    address = entry.unique_id
    # The config flow sets the address as the unique ID.
    assert address is not None  # noqa: S101
    # The probe does not advertise while it is in its charger or connected to
    # the MEATER app. Home Assistant retries the setup, and reloads the entry
    # when it discovers the probe again.
    if not (
        ble_device := async_ble_device_from_address(hass, address, connectable=True)
    ):
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="device_not_found",
            translation_placeholders={"address": address},
        )
    probe = MeaterProbe(ble_device)
    try:
        await probe.connect()
    except MeaterError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"address": address, "error": str(err)},
        ) from err

    coordinator = MeaterCoordinator(hass, entry, probe)
    coordinator.async_start()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MeaterConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
