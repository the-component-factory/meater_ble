"""Tests for the MEATER BLE sensors."""

from collections.abc import Callable, Coroutine
from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from aiomeater_ble import MeaterConnectionError, MeaterTemperatures
from bleak.backends.device import BLEDevice
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)
from pytest_homeassistant.components.bluetooth import inject_bluetooth_service_info
from syrupy.assertion import SnapshotAssertion

from . import setup_integration
from .conftest import ADDRESS, MEATER_SERVICE_INFO, MEATER_SERVICE_INFO_NEW_DATA

TIP = "sensor.meater_5eef_tip_temperature"
AMBIENT = "sensor.meater_5eef_ambient_temperature"
BATTERY = "sensor.meater_5eef_battery"


@pytest.fixture
async def setup(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_probe: MagicMock
) -> None:
    """Set up the integration with a connected probe."""
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await setup_integration(hass, mock_config_entry)


def _push(probe: MagicMock) -> None:
    for callback in probe.callbacks:
        callback()


def _disconnect(probe: MagicMock) -> None:
    probe.connected = False
    _push(probe)


def _connect(probe: MagicMock) -> Callable[[], Coroutine[Any, Any, None]]:
    async def _connect_probe() -> None:
        probe.connected = True
        _push(probe)

    return _connect_probe


@pytest.mark.usefixtures("setup")
async def test_entities(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the sensor entities."""
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.usefixtures("setup")
async def test_new_readings(hass: HomeAssistant, mock_probe: MagicMock) -> None:
    """Test the sensors show the readings that the probe pushes."""
    mock_probe.temperatures = MeaterTemperatures(tip=54.5, ambient=180.25)
    mock_probe.battery = 70
    _push(mock_probe)
    await hass.async_block_till_done()

    assert hass.states.get(TIP).state == "54.5"
    assert hass.states.get(AMBIENT).state == "180.25"
    assert hass.states.get(BATTERY).state == "70"


@pytest.mark.usefixtures("setup")
async def test_no_readings(hass: HomeAssistant, mock_probe: MagicMock) -> None:
    """Test the sensors are unknown without readings."""
    mock_probe.temperatures = None
    mock_probe.battery = None
    _push(mock_probe)
    await hass.async_block_till_done()

    for entity_id in (TIP, AMBIENT, BATTERY):
        assert hass.states.get(entity_id).state == "unknown"


@pytest.mark.usefixtures("setup")
async def test_reconnect_on_advertisement(
    hass: HomeAssistant,
    mock_probe: MagicMock,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test the sensors are unavailable until the probe connects again."""
    mock_probe.connect.side_effect = MeaterConnectionError("Busy")
    _disconnect(mock_probe)
    # A second update while disconnected logs nothing new.
    _push(mock_probe)
    await hass.async_block_till_done()
    assert hass.states.get(TIP).state == STATE_UNAVAILABLE
    assert caplog.text.count("Lost the connection to MEATER 5EEF") == 1

    mock_probe.connect.reset_mock()
    mock_probe.connect.side_effect = _connect(mock_probe)
    # The probe advertises again when nothing is connected to it.
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO_NEW_DATA)
    # The reconnect waits for the cooldown after the failed attempt.
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    mock_probe.connect.assert_awaited_once()
    mock_probe.set_ble_device.assert_called()
    assert hass.states.get(TIP).state == "22.0"
    assert "Connected to MEATER 5EEF again" in caplog.text


@pytest.mark.usefixtures("setup")
async def test_reconnect_periodically(
    hass: HomeAssistant, mock_probe: MagicMock, freezer: FrozenDateTimeFactory
) -> None:
    """Test the coordinator tries to connect again every 30 seconds."""
    mock_probe.connect.side_effect = MeaterConnectionError("Out of range")
    _disconnect(mock_probe)
    await hass.async_block_till_done()
    assert hass.states.get(TIP).state == STATE_UNAVAILABLE

    mock_probe.connect.side_effect = _connect(mock_probe)
    # The device stays known, as the time jump makes Home Assistant forget it.
    with patch(
        "custom_components.meater_ble.coordinator.async_ble_device_from_address",
        return_value=BLEDevice(ADDRESS, "MEATER", None),
    ):
        freezer.tick(timedelta(seconds=31))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    assert hass.states.get(TIP).state == "22.0"


@pytest.mark.usefixtures("setup")
async def test_reconnect_probe_not_seen(
    hass: HomeAssistant, mock_probe: MagicMock
) -> None:
    """Test the coordinator does not connect to a probe that does not advertise."""
    mock_probe.connect.reset_mock()
    with patch(
        "custom_components.meater_ble.coordinator.async_ble_device_from_address",
        return_value=None,
    ):
        _disconnect(mock_probe)
        await hass.async_block_till_done()

    mock_probe.connect.assert_not_called()
    assert hass.states.get(TIP).state == STATE_UNAVAILABLE


@pytest.mark.usefixtures("setup")
async def test_no_reconnect_while_connected(
    hass: HomeAssistant, mock_probe: MagicMock, freezer: FrozenDateTimeFactory
) -> None:
    """Test advertisements and the interval do not connect while connected."""
    mock_probe.connect.reset_mock()

    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO_NEW_DATA)
    freezer.tick(timedelta(seconds=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    mock_probe.connect.assert_not_called()
    assert hass.states.get(TIP).state == "22.0"


async def test_internal_temperatures(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_probe: MagicMock
) -> None:
    """Test a probe with sensors between the tip and the handle."""
    mock_probe.temperatures = MeaterTemperatures(
        tip=19.90625,
        ambient=20.9375,
        internal=(19.9375, 19.9375, 19.96875, 19.96875),
    )
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await setup_integration(hass, mock_config_entry)

    assert [
        hass.states.get(f"sensor.meater_5eef_internal_temperature_{number}").state
        for number in range(1, 5)
    ] == ["19.9375", "19.9375", "19.96875", "19.96875"]

    mock_probe.temperatures = None
    _push(mock_probe)
    await hass.async_block_till_done()

    assert (
        hass.states.get("sensor.meater_5eef_internal_temperature_1").state == "unknown"
    )
