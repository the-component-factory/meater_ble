"""Config flow for the MEATER BLE integration."""

from typing import Any

from aiomeater_ble import PROBE_SERVICE_UUIDS
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
import probatio

from .const import DOMAIN


def _title(service_info: BluetoothServiceInfoBleak) -> str:
    """Return a name that tells probes apart, as all are named MEATER."""
    return f"{service_info.name} {service_info.address[-5:].replace(':', '')}"


class MeaterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for MEATER BLE."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_titles: dict[str, str] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a probe that Bluetooth discovery found."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery_info = discovery_info
        self.context["title_placeholders"] = {"name": _title(discovery_info)}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the discovered probe."""
        # The Bluetooth step sets the discovery info before it calls this step.
        assert self._discovery_info is not None  # noqa: S101
        title = _title(self._discovery_info)
        if user_input is not None:
            return self.async_create_entry(title=title, data={})
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm", description_placeholders={"name": title}
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick a probe that Home Assistant sees."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=self._discovered_titles[address], data={}
            )

        configured = self._async_current_ids(include_ignore=False)
        for service_info in async_discovered_service_info(self.hass):
            if (
                service_info.address not in configured
                and not PROBE_SERVICE_UUIDS.isdisjoint(service_info.service_uuids)
            ):
                self._discovered_titles[service_info.address] = _title(service_info)
        if not self._discovered_titles:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_ADDRESS): probatio.In(self._discovered_titles)}
            ),
        )
