# VC-BLELIGHT Home Assistant Integration

VC-BLELIGHT is a custom Home Assistant integration intended as a **Raingel APP replacement** for compatible VC-BLELIGHT devices. It communicates locally over Bluetooth and requires a working Home Assistant installation with Bluetooth connectivity to the device.

## Features

- **Power, RGB Color & Brightness:** On/off control, native Home Assistant RGB color wheel, and brightness scaling (`0–100%` app default or `0–255` legacy option).
- **All Built-in Effects:**
  - **Magic IC:** All 18 effects with sub-mode variants (Forward/Reverse, Section, Multicolor, Alternate, Curtain Up/Down).
  - **RGB:** Shade, Jump, Breathing, Flash.
  - **2-Path:** All 17 2-path preset scenes.
  - **Sphere Projector:** Shade, Jump, Breathing, Flash.
- **Effect Speed & Color Presets:** Adjustable **Effect speed** slider (`1–100%`) and selectable **Effect color presets** (19 Magic / 30 RGB / 8 Sphere palettes).
- **Music / Mic Modes:** Built-in device microphone reactive modes (`Classic`, `Soft`/`Roll`, `Dynamic`/`Energy`, `Disco`/`Spectrum`) plus **Music sensitivity** (`0–100%`).
- **LED Strip Configuration:** **IC pixel count** (`16–2048`) for addressable strips and **Wire order** (`RGB`, `RBG`, `GRB`, `GBR`, `BRG`, `BGR`).
- **White / CCT & Sphere Controls (hardware-dependent):** Dedicated **White channel** and **Color temperature level** controls for capable groups, plus **Motor** and **Laser** switches and speed sliders for Sphere projectors.
- **Flexible Setup & Bluetooth Friendly:** Automatic Bluetooth discovery (`VC-BLELIGHT*` / `0xAF30`), manual MAC address entry, device profile override (`auto`, `rgb`, `magic`, `two_path`, `sphere`) in integration options, and automatic 60-second idle disconnect so it does not hog adapter connection slots or permanently lock out the phone app.

## Installation

### Home Assistant Marketplace (recommended)

1. In Home Assistant, go to **Settings → Marketplace**.
2. Click **Install from link** in the top right.
3. Paste the repository URL:

   ```text
   https://github.com/gedorin/vc-blelight
   ```

4. Click on the new **VC-BLELIGHT** integration and click **Install**.
5. Restart Home Assistant, then go to **Settings → Devices & services** to confirm the discovered **VC-BLELIGHT** device (or click **Add integration** and search for **VC-BLELIGHT**).

### Manual

1. Copy the repository contents into your Home Assistant configuration directory under `custom_components/vc_blelight/`, so the path is:

   ```text
   <Home Assistant config>/custom_components/vc_blelight/
   ```

2. Restart Home Assistant.
3. In Home Assistant, go to **Settings → Devices & services → Add integration**.
4. Search for **VC-BLELIGHT** and follow the prompts. A nearby device may be discovered automatically; otherwise, use the manual setup and enter its Bluetooth MAC address.

Home Assistant must have a Bluetooth adapter or another supported Bluetooth connection (such as an ESPHome Bluetooth proxy) that can reach the device. Keep the device in range during setup and use.

## Using the integration

The integration adds a light entity for power, brightness, color, and supported effects. Depending on the device, it may also expose controls for effect speed, music modes, color presets, LED settings, and sphere projector motor or laser functions.

Use the integration's options to select a device profile or adjust the brightness scale if needed.

## Notes

- This integration connects locally over Bluetooth; it does not require the Raingel APP to control the device from Home Assistant.
- Available controls depend on the connected device and its hardware profile.
- This is a custom integration and is not part of Home Assistant Core.
