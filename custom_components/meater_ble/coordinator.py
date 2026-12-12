"""Coordinator for the MEATER BLE integration."""

from datetime import timedelta

from aiomeater_ble import MeaterError, MeaterProbe
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
    async_ble_device_from_address,
    async_register_callback,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, LOGGER

type MeaterConfigEntry = ConfigEntry[MeaterCoordinator]

# The probe pushes its readings. The interval only sets how often the
# coordinator tries to connect again while the probe is disconnected.
RECONNECT_INTERVAL = timedelta(seconds=30)


class MeaterCoordinator(DataUpdateCoordinator[None]):
    """Keep the connection to a MEATER probe and push its readings.

    The entities read the readings from the probe.
    """

    config_entry: MeaterConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: MeaterConfigEntry, probe: MeaterProbe
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=RECONNECT_INTERVAL,
        )
        self.probe = probe

    @callback
    def async_start(self) -> None:
        """Follow the connection state and the advertisements of the probe."""
        entry = self.config_entry
        entry.async_on_unload(self.probe.register_callback(self._handle_probe_update))
        # A probe advertises only when nothing is connected to it.
        entry.async_on_unload(
            async_register_callback(
                self.hass,
                self._handle_advertisement,
                BluetoothCallbackMatcher(address=self.probe.address, connectable=True),
                BluetoothScanningMode.ACTIVE,
            )
        )

    async def async_shutdown(self) -> None:
        """Disconnect, so the MEATER app can connect to the probe."""
        await super().async_shutdown()
        await self.probe.disconnect()

    async def _async_update_data(self) -> None:
        """Connect to the probe when it is disconnected."""
        if self.probe.connected:
            return
        address = self.probe.address
        if not (
            ble_device := async_ble_device_from_address(
                self.hass, address, connectable=True
            )
        ):
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="device_not_found",
                translation_placeholders={"address": address},
            )
        self.probe.set_ble_device(ble_device)
        try:
            await self.probe.connect()
        except MeaterError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"address": address, "error": str(err)},
            ) from err

    @callback
    def _handle_probe_update(self) -> None:
        if self.probe.connected:
            if not self.last_update_success:
                LOGGER.info("Connected to %s again", self.config_entry.title)
            self.async_set_updated_data(None)
            return
        if self.last_update_success:
            # A probe goes back in its charger after each cook, so this is no
            # error.
            LOGGER.info("Lost the connection to %s", self.config_entry.title)
            self.last_update_success = False
            self.async_update_listeners()
        self._request_reconnect()

    @callback
    def _handle_advertisement(
        self, service_info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        if not self.probe.connected:
            self._request_reconnect()

    @callback
    def _request_reconnect(self) -> None:
        self.config_entry.async_create_background_task(
            self.hass, self.async_request_refresh(), f"{DOMAIN} reconnect"
        )
