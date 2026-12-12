"""Fixtures for the MEATER BLE integration tests."""

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

from aiomeater_ble import MeaterTemperatures
from homeassistant.helpers.service_info.bluetooth import BluetoothServiceInfo
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.meater_ble.const import DOMAIN

ADDRESS = "B8:1F:5E:4A:5E:EF"
PRO_ADDRESS = "B8:1F:5E:44:EC:8D"


def _service_info(
    address: str, name: str, service_uuid: str, manufacturer_data: str
) -> BluetoothServiceInfo:
    return BluetoothServiceInfo(
        name=name,
        address=address,
        rssi=-62,
        manufacturer_data={891: bytes.fromhex(manufacturer_data)},
        service_data={},
        service_uuids=["0000180a-0000-1000-8000-00805f9b34fb", service_uuid],
        source="local",
    )


MEATER_SERVICE_INFO = _service_info(
    ADDRESS, "MEATER", "a75cc7fc-c956-488f-ac2a-2dbc08b63a04", "004c0b823523a398ea"
)
# Home Assistant only passes on an advertisement when its data changes.
MEATER_SERVICE_INFO_NEW_DATA = _service_info(
    ADDRESS, "MEATER", "a75cc7fc-c956-488f-ac2a-2dbc08b63a04", "014c0b823523a398ea"
)
MEATER_PRO_SERVICE_INFO = _service_info(
    PRO_ADDRESS,
    "MEATER+",
    "c9e2746c-59f1-4e54-a0dd-e1e54555cf8b",
    "804c0b823523a398eb",
)
NOT_MEATER_SERVICE_INFO = BluetoothServiceInfo(
    name="Other",
    address="AA:BB:CC:DD:EE:FF",
    rssi=-60,
    manufacturer_data={},
    service_data={},
    service_uuids=["0000180f-0000-1000-8000-00805f9b34fb"],
    source="local",
)


@pytest.fixture(autouse=True)
def mock_bluetooth(enable_bluetooth: None) -> None:
    """Auto mock Bluetooth."""


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Override async_setup_entry."""
    with patch(
        "custom_components.meater_ble.async_setup_entry", return_value=True
    ) as mock_setup:
        yield mock_setup


@pytest.fixture
def mock_probe() -> Generator[MagicMock]:
    """Mock the MEATER probe."""
    with patch("custom_components.meater_ble.MeaterProbe", autospec=True) as mock:
        probe = mock.return_value
        probe.address = ADDRESS
        probe.connected = True
        probe.temperatures = MeaterTemperatures(tip=22.0, ambient=25.125)
        probe.battery = 80
        probe.serial_number = "12F1F82804D54FB6"
        probe.firmware_revision = "v1.0.5_4"
        probe.hardware_revision = "01|00"
        probe.callbacks = []

        def _register_callback(callback: MagicMock) -> MagicMock:
            probe.callbacks.append(callback)
            return MagicMock()

        probe.register_callback.side_effect = _register_callback
        yield probe


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a MEATER BLE config entry."""
    return MockConfigEntry(domain=DOMAIN, title="MEATER 5EEF", unique_id=ADDRESS)
