# MEATER BLE for Home Assistant

A Home Assistant custom integration for [MEATER](https://store.meater.com/) wireless meat thermometers. It reads the probe over Bluetooth Low Energy, locally, through the Home Assistant Bluetooth integration. It needs no MEATER Cloud account.

## Supported devices

- MEATER and MEATER+
- MEATER Pro and MEATER 2 Plus

Home Assistant connects to the probe itself. The MEATER Pro and MEATER 2 Plus charger also advertises over Bluetooth, but it sends no readings, so Home Assistant does not offer it.

## Features

Each probe is a device with these sensors:

- **Tip temperature**: the temperature at the tip of the probe, in the meat.
- **Ambient temperature**: the temperature of the air around the probe. The MEATER and MEATER+ measure it in the handle and correct it with the tip temperature, like the MEATER app does. The MEATER Pro and MEATER 2 Plus report it from the sensor in the handle.
- **Internal temperature 1 to 4**: only on the MEATER Pro and MEATER 2 Plus. These are the four sensors between the tip and the handle. Sensor 1 is the closest to the tip.
- **Battery**: the battery level of the probe. The MEATER and MEATER+ report it in steps of 10 %.

The device shows the serial number, firmware revision and hardware revision that the probe reports, when the probe has them.

### Data updates

Home Assistant keeps a Bluetooth connection to the probe. The probe sends a new reading when a value changes. When the connection drops, the sensors become unavailable. Home Assistant connects again when it sees the probe advertise, and tries every 30 seconds.

## Requirements

- The [Bluetooth](https://www.home-assistant.io/integrations/bluetooth/) integration with an adapter or an ESPHome Bluetooth proxy that can connect to devices (an active connection, not only passive scanning).
- The probe must be in range of that adapter or proxy. The probe has a short range, so put a proxy near the grill or the oven.

## Installation

### Marketplace

1. In Home Assistant, go to **Settings** > **Marketplace**.
2. Add `https://github.com/the-component-factory/meater_ble` as a custom repository with the type **Integration**.
3. Install **MEATER BLE**.
4. Restart Home Assistant.

### Manual

Copy `custom_components/meater_ble` into the `custom_components` folder of your Home Assistant configuration. Then restart Home Assistant.

## Configuration

1. Take the probe out of its charger. Close the MEATER app on your phone, or turn off Bluetooth on the phone.
2. Home Assistant finds the probe and shows a **Discovered** card. Select **Add**.

To add a probe by hand, go to **Settings** > **Devices & services** > **Add integration** and select **MEATER BLE**. Select the probe in the list. The list shows the probes that Home Assistant sees now.

Each probe gets a name with the last four characters of its Bluetooth address, for example **MEATER 5EEF**. Add each probe of a MEATER Block or a multi-probe kit separately.

The integration has no other settings.

## Use cases

- Get a notification when the meat reaches its target temperature, also when your phone is not near the grill.
- Show the cook on a dashboard on a wall tablet in the kitchen.
- Keep a history of your cooks in Home Assistant, to compare the next cook with the last one.
- Get a warning when the oven or the smoker gets too hot or too cold.

## Examples

The entity IDs below are for a probe with the name "MEATER 5EEF".

### Notify when the meat is done

```yaml
automation:
  - alias: "Notify when the meat is done"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.meater_5eef_tip_temperature
        above: 56
    actions:
      - action: notify.notify
        data:
          message: "The meat is at {{ states('sensor.meater_5eef_tip_temperature') }} °C."
```

### Warn when the smoker gets too hot

```yaml
automation:
  - alias: "Warn when the smoker gets too hot"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.meater_5eef_ambient_temperature
        above: 135
        for:
          minutes: 5
    actions:
      - action: notify.notify
        data:
          message: "The smoker is at {{ states('sensor.meater_5eef_ambient_temperature') }} °C."
```

## Limitations

- A probe accepts one connection at a time. While Home Assistant is connected, the MEATER app and the MEATER Block cannot connect to the probe. To use the app, disable the config entry first: go to **Settings** > **Devices & services** > **MEATER BLE**, select the three dots next to the probe, and select **Disable**.
- While the MEATER app or the MEATER Block is connected to the probe, the probe does not advertise and Home Assistant cannot connect.
- The probe does not advertise while it is in its charger. The sensors are unavailable until you take the probe out.
- The integration does not show cook programs, target temperatures or time estimates. These are features of the MEATER app and the MEATER Cloud, not of the probe.
- The data formats come from community reverse engineering, not from Apption Labs. A firmware update can change them.

## Troubleshooting

### The probe is not discovered

1. Take the probe out of its charger.
2. Close the MEATER app on all phones and tablets, or turn off their Bluetooth. Remove the probe from a MEATER Block.
3. Make sure that a Bluetooth adapter or an ESPHome Bluetooth proxy is near the probe.

### The sensors are unavailable

Home Assistant lost the connection to the probe. This is normal when you put the probe back in its charger. Otherwise, do the checks in [The probe is not discovered](#the-probe-is-not-discovered). Home Assistant connects again when it sees the probe.

If the connection drops often, move the Bluetooth proxy nearer to the probe. Metal grills and ovens block the signal.

### The ambient temperature differs from the MEATER app

The MEATER app does not publish how it computes the ambient temperature. The integration uses the formula that the community found. The value can differ a little from the app.

## Removal

1. Go to **Settings** > **Devices & services** and select **MEATER BLE**.
2. Select the three dots next to the probe, and then select **Delete**. Home Assistant disconnects from the probe, and the MEATER app can connect again.
3. Optional: to remove the integration files, go to **Settings** > **Marketplace**, open **MEATER BLE**, and select **Remove**. Then restart Home Assistant.

## Credits

The data formats come from [meaterble](https://github.com/nathanfaber/meaterble) and [meater-pro-display](https://github.com/yyrliu/meater-pro-display). The protocol code is in [aiomeater-ble](https://github.com/the-component-factory/python-meater-ble).
