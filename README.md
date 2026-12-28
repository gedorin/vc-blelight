# VC-BLELIGHT Home Assistant Integration

VC-BLELIGHT is a custom Home Assistant integration intended as a **Raingel APP replacement** for compatible VC-BLELIGHT devices. It communicates with the device over Bluetooth and requires a working Home Assistant installation with Bluetooth connectivity to the device.

## Installation

1. Copy the `vc_blelight` folder into your Home Assistant configuration directory under `custom_components`, so the path is:

   ```text
   <Home Assistant config>/custom_components/vc_blelight/
   ```

2. Restart Home Assistant.
3. In Home Assistant, go to **Settings → Devices & services → Add integration**.
4. Search for **VC-BLELIGHT** and follow the prompts. A nearby device may be discovered automatically; otherwise, use the manual setup and enter its Bluetooth MAC address.

Home Assistant must have a Bluetooth adapter or another supported Bluetooth connection that can reach the device. Keep the device in range during setup and use.

## Using the integration

The integration adds a light entity for power, brightness, color, and supported effects. Depending on the device, it may also expose controls for effect speed, music modes, color presets, LED settings, and sphere projector motor or laser functions.

Use the integration's options to select a device profile or adjust the brightness scale if needed.

## Notes

- This integration connects locally over Bluetooth; it does not require the Raingel APP to control the device from Home Assistant.
- Available controls depend on the connected device and its hardware profile.
- This is a custom integration and is not part of Home Assistant Core.
