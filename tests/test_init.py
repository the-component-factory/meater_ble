"""Tests for the MEATER BLE integration setup."""

from unittest.mock import MagicMock

from aiomeater_ble import MeaterConnectionError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.bluetooth import inject_bluetooth_service_info
from syrupy.assertion import SnapshotAssertion

from custom_components.meater_ble.const import DOMAIN

from . import setup_integration
from .conftest import ADDRESS, MEATER_SERVICE_INFO


async def test_setup_and_unload(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_probe: MagicMock
) -> None:
    """Test setting up and unloading disconnects from the probe."""
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    mock_probe.connect.assert_awaited_once()

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
    mock_probe.disconnect.assert_awaited_once()


async def test_device_info(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    snapshot: SnapshotAssertion,
    mock_probe: MagicMock,
) -> None:
    """Test the device of the probe."""
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await setup_integration(hass, mock_config_entry)

    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, ADDRESS), mock_config_entry.entry_id
    )
    assert device == snapshot


async def test_probe_not_found(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_probe: MagicMock
) -> None:
    """Test the setup retries when Home Assistant does not see the probe."""
    await setup_integration(hass, mock_config_entry)

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
    mock_probe.connect.assert_not_called()


async def test_connection_error(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_probe: MagicMock
) -> None:
    """Test the setup retries when the probe refuses the connection."""
    mock_probe.connect.side_effect = MeaterConnectionError("Busy")
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await setup_integration(hass, mock_config_entry)

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
