"""Tests for the MEATER BLE config flow."""

from unittest.mock import AsyncMock

from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.bluetooth import inject_bluetooth_service_info

from custom_components.meater_ble.const import DOMAIN

from .conftest import (
    ADDRESS,
    MEATER_PRO_SERVICE_INFO,
    MEATER_SERVICE_INFO,
    NOT_MEATER_SERVICE_INFO,
    PRO_ADDRESS,
)


async def test_bluetooth_discovery(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test adding a probe that Bluetooth discovery found."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=MEATER_SERVICE_INFO
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "bluetooth_confirm"
    assert result["description_placeholders"] == {"name": "MEATER 5EEF"}

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "MEATER 5EEF"
    assert result["data"] == {}
    assert result["result"].unique_id == ADDRESS
    assert len(mock_setup_entry.mock_calls) == 1


async def test_bluetooth_discovery_already_configured(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test discovery of a configured probe aborts."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=MEATER_SERVICE_INFO
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.usefixtures("mock_setup_entry")
async def test_user_flow(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test picking a probe that Home Assistant sees."""
    mock_config_entry.add_to_hass(hass)
    for service_info in (
        MEATER_SERVICE_INFO,
        MEATER_PRO_SERVICE_INFO,
        NOT_MEATER_SERVICE_INFO,
    ):
        inject_bluetooth_service_info(hass, service_info)
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    # The configured probe and the other device are not offered.
    assert result["data_schema"].schema[CONF_ADDRESS].container == {
        PRO_ADDRESS: "MEATER+ EC8D"
    }

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: PRO_ADDRESS}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "MEATER+ EC8D"
    assert result["result"].unique_id == PRO_ADDRESS


async def test_user_flow_no_devices(hass: HomeAssistant) -> None:
    """Test the user flow aborts when Home Assistant sees no probe."""
    inject_bluetooth_service_info(hass, NOT_MEATER_SERVICE_INFO)
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices_found"


async def test_user_flow_configured_meanwhile(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test the user flow aborts when the probe was added in the meantime."""
    inject_bluetooth_service_info(hass, MEATER_SERVICE_INFO)
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: ADDRESS}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
