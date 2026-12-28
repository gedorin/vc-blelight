"""Pure BLE protocol definitions and packet builders for VC-BLELIGHT."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Final

# GATT & advertising identifiers (from StripBleManager.java & BuildConfig.java)
SCAN_SERVICE_UUID: Final = "0000af30-0000-1000-8000-00805f9b34fb"
SERVICE_UUID: Final = "0000ae30-0000-1000-8000-00805f9b34fb"
WRITE_CHAR_UUID: Final = "0000ae01-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR_UUID: Final = "0000ae02-0000-1000-8000-00805f9b34fb"

MANUFACTURER_ID: Final = 22872  # 0x5958 (BuildConfig.APP_ID)
LOCAL_NAME_PREFIX: Final = "VC-BLELIGHT"

# Command IDs (from StripManager.java)
CMD_POWER: Final = 0x01
CMD_BRIGHTNESS: Final = 0x02
CMD_COLOR: Final = 0x03
CMD_DEVICE_MIC: Final = 0x04
CMD_DELAY: Final = 0x05
CMD_MODE: Final = 0x07
CMD_DATETIME: Final = 0x08
CMD_TIMER_LEGACY: Final = 0x0C
CMD_ALARM: Final = 0x0D
CMD_IC_ORDER: Final = 0x0E
CMD_IC_LENGTH: Final = 0x0F
CMD_RECORDER_FRAME: Final = 0x10
CMD_OPEN_PHONE_MIC: Final = 0x11
CMD_RGB_ORDER_LEGACY: Final = 0x12
CMD_MOTOR: Final = 0x15
CMD_LASER: Final = 0x17

# Device groups (StripDevice.DeviceGroup)
GROUP_DIM: Final = 1
GROUP_CCT: Final = 2
GROUP_RGB: Final = 3
GROUP_RGBW: Final = 4
GROUP_RGBC: Final = 5
GROUP_RGBCW: Final = 6
GROUP_MAGIC: Final = 16
GROUP_MAGIC_W_2PATH: Final = 17
GROUP_MAGIC_C_2PATH: Final = 18
GROUP_SPHERE: Final = 19
GROUP_MAGIC_W: Final = 20
GROUP_MAGIC_CW: Final = 21

GROUP_NAMES: Final[dict[int, str]] = {
    GROUP_DIM: "DIM",
    GROUP_CCT: "CCT",
    GROUP_RGB: "RGB",
    GROUP_RGBW: "RGBW",
    GROUP_RGBC: "RGBC",
    GROUP_RGBCW: "RGBCW",
    GROUP_MAGIC: "Magic IC",
    GROUP_MAGIC_W_2PATH: "Magic 2-Path (W)",
    GROUP_MAGIC_C_2PATH: "Magic 2-Path (C)",
    GROUP_SPHERE: "Sphere Projector",
    GROUP_MAGIC_W: "Magic IC (W)",
    GROUP_MAGIC_CW: "Magic IC (CW)",
}

TYPE_NAMES: Final[dict[int, str]] = {
    1: "Bulb",
    2: "Strip",
    3: "Ceiling",
    4: "Flood",
    5: "Spot",
}

MAGIC_GROUPS: Final = frozenset({GROUP_MAGIC, GROUP_MAGIC_W, GROUP_MAGIC_CW})
TWO_PATH_GROUPS: Final = frozenset({GROUP_MAGIC_W_2PATH, GROUP_MAGIC_C_2PATH})
CCT_GROUPS: Final = frozenset({GROUP_CCT, GROUP_RGBC, GROUP_RGBCW, GROUP_MAGIC_CW})
WHITE_GROUPS: Final = frozenset({GROUP_RGBW, GROUP_RGBCW, GROUP_SPHERE, GROUP_MAGIC_W})

# Wire orders (IcOrder command 0x0E, 1-indexed)
WIRE_ORDERS: Final[dict[str, int]] = {
    "RGB": 1,
    "RBG": 2,
    "GRB": 3,
    "GBR": 4,
    "BRG": 5,
    "BGR": 6,
}

# IC count limits (MagicOrderSettingActivity.java)
IC_COUNT_MIN: Final = 16
IC_COUNT_MAX: Final = 2048

# Countdown delay limits (DelayDetailFragment.java)
DELAY_MINUTES_MIN: Final = 0
DELAY_MINUTES_MAX: Final = 23 * 60 + 59  # 1439

# Device mic / music modes (RgbEffectView.java & MagicEffectView.java)
RGB_MUSIC_MODES: Final[dict[str, int]] = {
    "Classic": 0,
    "Soft": 1,
    "Dynamic": 2,
    "Disco": 3,
}

MAGIC_MUSIC_MODES: Final[dict[str, int]] = {
    "Classic": 0,
    "Roll": 1,
    "Energy": 2,
    "Spectrum": 3,
}

# Weekly alarm bitmask constants (Alarm.WEEK)
WEEK_MONDAY: Final = 1
WEEK_TUESDAY: Final = 2
WEEK_WEDNESDAY: Final = 4
WEEK_THURSDAY: Final = 8
WEEK_FRIDAY: Final = 16
WEEK_SATURDAY: Final = 32
WEEK_SUNDAY: Final = 64


@dataclass(frozen=True)
class ColorPreset:
    """Color palette preset encoded in nibble-packed hex format."""

    name: str
    color_count: int
    hex_value: str


@dataclass(frozen=True)
class EffectDefinition:
    """Definition of a built-in VC-BLELIGHT effect/scene."""

    name: str
    kind: str  # "rgb", "magic", "two_path", "sphere"
    mode_byte: int  # Mode ID (1-4 for rgb/sphere, pre-shifted byte for magic/two_path)


@dataclass(frozen=True)
class AlarmEntry:
    """Single alarm schedule slot (max 6 enabled per packet)."""

    hour: int
    minute: int
    turn_on: bool
    weeks: int = 0x7F  # Everyday bitmask


# RGB / Sphere base scenes (R.array.scene_rgb, 1-indexed)
RGB_SCENES: Final[tuple[tuple[str, int], ...]] = (
    ("Shade", 1),
    ("Jump", 2),
    ("Breathing", 3),
    ("Flash", 4),
)

# RGB color presets (Mode.RGB_MODES & R.array.mode_rgb_colors, 30 entries)
RGB_COLOR_PRESETS: Final[tuple[ColorPreset, ...]] = (
    ColorPreset("OR WT", 2, "67"),
    ColorPreset("VT OR", 2, "56"),
    ColorPreset("CYAN VT", 2, "45"),
    ColorPreset("YE CYAN", 2, "34"),
    ColorPreset("BU YE", 2, "23"),
    ColorPreset("GN BU", 2, "12"),
    ColorPreset("RD GN", 2, "01"),
    ColorPreset("VT OR WT", 3, "5670"),
    ColorPreset("CYAN VT OR", 3, "4560"),
    ColorPreset("YE CYAN VT", 3, "3450"),
    ColorPreset("BU YE CYAN", 3, "2340"),
    ColorPreset("GN BU YE", 3, "1230"),
    ColorPreset("RD GN BU", 3, "0120"),
    ColorPreset("CYAN VT OR WT", 4, "4567"),
    ColorPreset("YE CYAN VT OR", 4, "3456"),
    ColorPreset("BU YE CYAN VT", 4, "2345"),
    ColorPreset("GN BU YE CYAN", 4, "1234"),
    ColorPreset("RD GN BU YE", 4, "0123"),
    ColorPreset("YE CYAN VT OR WT", 5, "345670"),
    ColorPreset("BU YE CYAN VT OR", 5, "234560"),
    ColorPreset("GN BU YE CYAN VT", 5, "123450"),
    ColorPreset("RD GN BU YE CYAN", 5, "012340"),
    ColorPreset("BU YE CYAN VT OR WT", 6, "234567"),
    ColorPreset("GN BU YE CYAN VT OR", 6, "123456"),
    ColorPreset("RD GN BU YE CYAN VT", 6, "012345"),
    ColorPreset("RD OR YE GN CYAN BU VT", 7, "06314250"),
    ColorPreset("GN BU YE CYAN VT OR WT", 7, "12345670"),
    ColorPreset("RD GN BU YE CYAN VT OG", 7, "01234560"),
    ColorPreset("RD OR YE GN CYAN BU VT WT", 8, "06314257"),
    ColorPreset("RD GN BU YE CYAN VT OR WT", 8, "01234567"),
)

# Sphere color presets (Mode.SPHERE_MODES & R.array.mode_sphere_colors, 8 entries)
SPHERE_COLOR_PRESETS: Final[tuple[ColorPreset, ...]] = (
    ColorPreset("RD GN", 2, "01000000"),
    ColorPreset("RD BU", 2, "02000000"),
    ColorPreset("RD WT", 2, "07000000"),
    ColorPreset("GN BU", 2, "12000000"),
    ColorPreset("GN WT", 2, "17000000"),
    ColorPreset("BU WT", 2, "27000000"),
    ColorPreset("RD GN BU", 3, "01200000"),
    ColorPreset("RD GN BU WT", 4, "01270000"),
)

# Magic IC color presets (R.array.mode_colors, 19 entries, always 5 bytes)
MAGIC_COLOR_PRESETS: Final[tuple[ColorPreset, ...]] = (
    ColorPreset("RD GN", 2, "0201000000"),
    ColorPreset("RD BU", 2, "0202000000"),
    ColorPreset("GN BU", 2, "0212000000"),
    ColorPreset("RD GN BU", 3, "0301200000"),
    ColorPreset("BU YE CYAN", 3, "0323400000"),
    ColorPreset("CYAN VT OG", 3, "0345600000"),
    ColorPreset("RD GN BU YE", 4, "0401230000"),
    ColorPreset("GN BU YE CYAN", 4, "0412340000"),
    ColorPreset("BU YE CYAN VT", 4, "0423450000"),
    ColorPreset("RD GN BU YE CYAN", 5, "0501234000"),
    ColorPreset("GN BU YE CYAN VT", 5, "0512345000"),
    ColorPreset("BU YE CYAN VT OR", 5, "0523456000"),
    ColorPreset("RD GN BU YE CYAN VT", 6, "0601234500"),
    ColorPreset("GN BU YE CYAN VT OR", 6, "0612345600"),
    ColorPreset("BU YE CYAN VT OR WT", 6, "0623456700"),
    ColorPreset("RD GN BU YE CYAN VT OG", 7, "0701234560"),
    ColorPreset("GN BU YE CYAN VT OR WT", 7, "0712345670"),
    ColorPreset("RD OR YE GN CYAN BU VT", 7, "0706314250"),
    ColorPreset("RD GN BU YE CYAN VT OR WT", 8, "0801234567"),
)

# Magic IC effects (Mode.MAGIC_MODES 1-18 with all sub-mode bits from Mode.formatValue())
MAGIC_EFFECTS: Final[tuple[EffectDefinition, ...]] = (
    EffectDefinition("Shade", "magic", 1),
    EffectDefinition("Shade (Section)", "magic", 1 | (1 << 7)),
    EffectDefinition("Jump", "magic", 2),
    EffectDefinition("Jump (Section)", "magic", 2 | (1 << 7)),
    EffectDefinition("Breathing", "magic", 3),
    EffectDefinition("Breathing (Section)", "magic", 3 | (1 << 7)),
    EffectDefinition("Flash", "magic", 4),
    EffectDefinition("Flash (Section)", "magic", 4 | (1 << 7)),
    EffectDefinition("Meteor (Forward)", "magic", 5),
    EffectDefinition("Meteor (Reverse)", "magic", 5 | (1 << 6)),
    EffectDefinition("Stack (Forward)", "magic", 6),
    EffectDefinition("Stack (Reverse)", "magic", 6 | (1 << 6)),
    EffectDefinition("Float (Forward)", "magic", 7),
    EffectDefinition("Float (Reverse)", "magic", 7 | (1 << 6)),
    EffectDefinition("Follow Spot (Forward)", "magic", 8),
    EffectDefinition("Follow Spot (Reverse)", "magic", 8 | (1 << 6)),
    EffectDefinition("Wave (Forward)", "magic", 9),
    EffectDefinition("Wave (Reverse)", "magic", 9 | (1 << 6)),
    EffectDefinition("Water (Forward)", "magic", 10),
    EffectDefinition("Water (Reverse)", "magic", 10 | (1 << 6)),
    EffectDefinition("Rainbow (Forward)", "magic", 11),
    EffectDefinition("Rainbow (Reverse)", "magic", 11 | (1 << 6)),
    EffectDefinition("Blink", "magic", 12),
    EffectDefinition("Bounce", "magic", 13),
    EffectDefinition("Shuttle (Color)", "magic", 14),
    EffectDefinition("Shuttle (Multicolor)", "magic", 14 | (1 << 6)),
    EffectDefinition("Twinkle", "magic", 15),
    EffectDefinition("On/Off", "magic", 16),
    EffectDefinition("On/Off (Alternate)", "magic", 16 | (1 << 6)),
    EffectDefinition("Curtain Up", "magic", 17),
    EffectDefinition("Curtain Down", "magic", 17 | (1 << 6)),
    EffectDefinition("Alternate", "magic", 18),
)

RGB_EFFECTS: Final[tuple[EffectDefinition, ...]] = tuple(
    EffectDefinition(name, "rgb", mode_id) for name, mode_id in RGB_SCENES
)

SPHERE_EFFECTS: Final[tuple[EffectDefinition, ...]] = tuple(
    EffectDefinition(name, "sphere", mode_id) for name, mode_id in RGB_SCENES
)

# Two-Path effects (TwoPathModeEffectFragment.java: raw modeId 200-216 masked with & 0x1F)
TWO_PATH_EFFECTS: Final[tuple[EffectDefinition, ...]] = (
    EffectDefinition("Auto", "two_path", 200 & 0x1F),
    EffectDefinition("Multi Color", "two_path", 201 & 0x1F),
    EffectDefinition("Async Jump", "two_path", 202 & 0x1F),
    EffectDefinition("Async Fade", "two_path", 203 & 0x1F),
    EffectDefinition("Jump", "two_path", 204 & 0x1F),
    EffectDefinition("Fade", "two_path", 205 & 0x1F),
    EffectDefinition("Twinkle 1", "two_path", 206 & 0x1F),
    EffectDefinition("Twinkle 2", "two_path", 207 & 0x1F),
    EffectDefinition("Strobe 1", "two_path", 208 & 0x1F),
    EffectDefinition("Strobe 2", "two_path", 209 & 0x1F),
    EffectDefinition("Flick", "two_path", 210 & 0x1F),
    EffectDefinition("Breathe", "two_path", 211 & 0x1F),
    EffectDefinition("WW Flick", "two_path", 212 & 0x1F),
    EffectDefinition("WW Breathe", "two_path", 213 & 0x1F),
    EffectDefinition("RGBW Jump", "two_path", 214 & 0x1F),
    EffectDefinition("RGBW Flick", "two_path", 215 & 0x1F),
    EffectDefinition("In Waves", "two_path", 216 & 0x1F),
)

DEFAULT_RGB_PRESET: Final = "RD OR YE GN CYAN BU VT"
DEFAULT_MAGIC_PRESET: Final = "RD OR YE GN CYAN BU VT"
DEFAULT_SPHERE_PRESET: Final = "RD GN BU WT"


def _clamp_byte(value: int, minimum: int = 0, maximum: int = 255) -> int:
    return max(minimum, min(maximum, int(value)))


def parse_manufacturer_metadata(
    manufacturer_data: dict[int, bytes] | None,
) -> tuple[int | None, int | None]:
    """Extract (group, type) from manufacturer specific data (company ID 22872)."""
    if not manufacturer_data:
        return (None, None)
    payload = manufacturer_data.get(MANUFACTURER_ID)
    if payload is None or len(payload) != 2:
        return (None, None)
    return (payload[0], payload[1])


def resolve_profile(device_profile: str, device_group: int | None) -> str:
    """Resolve effective hardware profile from explicit option and detected group."""
    if device_profile != "auto":
        return device_profile
    if device_group in MAGIC_GROUPS:
        return "magic"
    if device_group in TWO_PATH_GROUPS:
        return "two_path"
    if device_group == GROUP_SPHERE:
        return "sphere"
    if device_group is not None:
        return "rgb"
    return "auto"


def get_effects_for_profile(profile: str) -> dict[str, EffectDefinition]:
    """Return ordered mapping of HA effect names to protocol EffectDefinition."""
    if profile == "rgb":
        return {eff.name: eff for eff in RGB_EFFECTS}
    if profile == "magic":
        return {eff.name: eff for eff in MAGIC_EFFECTS}
    if profile == "two_path":
        return {eff.name: eff for eff in TWO_PATH_EFFECTS}
    if profile == "sphere":
        return {eff.name: eff for eff in SPHERE_EFFECTS}

    # Unknown / auto profile: expose every built-in effect with unambiguous names
    combined: dict[str, EffectDefinition] = {}
    for eff in RGB_EFFECTS:
        combined[eff.name] = eff
    for eff in MAGIC_EFFECTS:
        combined[f"Magic: {eff.name}"] = eff
    for eff in TWO_PATH_EFFECTS:
        combined[f"2-Path: {eff.name}"] = eff
    return combined


def get_color_presets_for_profile(profile: str) -> dict[str, ColorPreset]:
    """Return color palette presets matching the effective device profile."""
    if profile == "magic":
        return {p.name: p for p in MAGIC_COLOR_PRESETS}
    if profile == "sphere":
        return {p.name: p for p in SPHERE_COLOR_PRESETS}
    if profile == "rgb":
        return {p.name: p for p in RGB_COLOR_PRESETS}
    # auto: RGB presets cover all 30 standard combos; Magic uses 19-entry subset mapped by name
    return {p.name: p for p in RGB_COLOR_PRESETS}


def get_music_modes_for_profile(profile: str) -> dict[str, int]:
    """Return device microphone music mode map for the effective profile."""
    if profile == "magic":
        return dict(MAGIC_MUSIC_MODES)
    return dict(RGB_MUSIC_MODES)


def find_magic_preset(name: str) -> ColorPreset:
    """Resolve a preset name to the closest 5-byte Magic color preset."""
    for preset in MAGIC_COLOR_PRESETS:
        if preset.name == name:
            return preset
    for preset in MAGIC_COLOR_PRESETS:
        if preset.name == DEFAULT_MAGIC_PRESET:
            return preset
    return MAGIC_COLOR_PRESETS[0]


def find_rgb_preset(name: str) -> ColorPreset:
    """Resolve a preset name to an RGB color preset."""
    for preset in RGB_COLOR_PRESETS:
        if preset.name == name:
            return preset
    for preset in RGB_COLOR_PRESETS:
        if preset.name == DEFAULT_RGB_PRESET:
            return preset
    return RGB_COLOR_PRESETS[0]


def find_sphere_preset(name: str) -> ColorPreset:
    """Resolve a preset name to a Sphere color preset."""
    for preset in SPHERE_COLOR_PRESETS:
        if preset.name == name:
            return preset
    for preset in SPHERE_COLOR_PRESETS:
        if preset.name == DEFAULT_SPHERE_PRESET:
            return preset
    return SPHERE_COLOR_PRESETS[0]


def build_power_cmd(is_on: bool) -> bytes:
    """Build command 0x01: Power On / Off."""
    return bytes((CMD_POWER, 0x01 if is_on else 0x00))


def build_brightness_cmd(level: int, max_value: int = 100) -> bytes:
    """Build command 0x02: Brightness (0-100 in official app, or 0-255 legacy)."""
    return bytes((CMD_BRIGHTNESS, _clamp_byte(level, 0, max_value)))


def build_rgb_cmd(red: int, green: int, blue: int) -> bytes:
    """Build command 0x03 (flag 0x00): Solid RGB color (7 bytes)."""
    return bytes(
        (
            CMD_COLOR,
            _clamp_byte(red),
            _clamp_byte(green),
            _clamp_byte(blue),
            0x00,
            0x00,
            0x00,
        )
    )


def build_white_cmd(white: int) -> bytes:
    """Build command 0x03 (flag 0x01): White / WB channel (7 bytes)."""
    return bytes((CMD_COLOR, 0x00, 0x00, 0x00, _clamp_byte(white), 0x00, 0x01))


def build_cct_cmd(cct: int) -> bytes:
    """Build command 0x03 (flag 0x01): CCT level 0=warm..255=cool (7 bytes)."""
    return bytes((CMD_COLOR, 0x00, 0x00, 0x00, 0x00, _clamp_byte(cct), 0x01))


def build_device_mic_cmd(mode_id: int, sensitivity: int) -> bytes:
    """Build command 0x04: Device microphone music mode & sensitivity (0-100)."""
    return bytes(
        (
            CMD_DEVICE_MIC,
            _clamp_byte(mode_id, 0, 3),
            _clamp_byte(sensitivity, 0, 100),
        )
    )


def build_delay_cmd(enable: bool, minutes: int) -> bytes:
    """Build command 0x05: Countdown delay timer (minutes uint16 LE, 1-1439)."""
    clamped = _clamp_byte(minutes, DELAY_MINUTES_MIN, DELAY_MINUTES_MAX)
    return bytes(
        (
            CMD_DELAY,
            0x01 if enable else 0x00,
            0x01,  # Byte 2 is hardcoded to 0x01 in StripManager.updateDelay
            clamped & 0xFF,
            (clamped >> 8) & 0xFF,
        )
    )


def build_effect_cmd(
    effect: EffectDefinition,
    speed: int,
    brightness: int,
    color_preset_name: str,
) -> bytes:
    """Build command 0x07 for RGB, Sphere, Magic IC, or Two-Path effect."""
    spd = _clamp_byte(speed, 0, 100)
    brt = _clamp_byte(brightness, 0, 100)

    if effect.kind == "rgb":
        preset = find_rgb_preset(color_preset_name)
        return (
            bytes((CMD_MODE, effect.mode_byte, spd, brt, preset.color_count))
            + bytes.fromhex(preset.hex_value)
        )
    if effect.kind == "sphere":
        preset = find_sphere_preset(color_preset_name)
        return (
            bytes((CMD_MODE, effect.mode_byte, spd, brt, preset.color_count))
            + bytes.fromhex(preset.hex_value)
        )
    if effect.kind == "magic":
        preset = find_magic_preset(color_preset_name)
        return bytes((CMD_MODE, effect.mode_byte, spd, brt)) + bytes.fromhex(
            preset.hex_value
        )
    # two_path: 4 bytes, empty color payload
    return bytes((CMD_MODE, effect.mode_byte & 0x1F, spd, brt))


def build_datetime_cmd(dt: datetime | None = None) -> bytes:
    """Build command 0x08: Sync device date & time (12 bytes)."""
    now = dt or datetime.now()
    year = now.year
    return bytes(
        (
            CMD_DATETIME,
            0x01,
            0x00,
            0x00,
            0x00,
            year & 0xFF,
            (year >> 8) & 0xFF,
            now.month,
            now.day,
            now.hour,
            now.minute,
            now.second,
        )
    )


def build_alarm_cmd(alarms: list[AlarmEntry]) -> bytes:
    """Build command 0x0D: Weekly alarms/schedules (max 6 enabled slots)."""
    entries = alarms[:6]
    if not entries:
        return bytes((CMD_ALARM, 0x00, 0x00))

    payload = bytearray((CMD_ALARM,))
    for idx, alarm in enumerate(entries):
        hour = _clamp_byte(alarm.hour, 0, 23)
        minute = _clamp_byte(alarm.minute, 0, 59)
        weeks = _clamp_byte(alarm.weeks, 0, 0x7F)
        payload.append(hour | (idx << 5))
        payload.append(minute | (0x80 if alarm.turn_on else 0x00))
        payload.append(weeks)
    return bytes(payload)


def build_ic_order_cmd(order_id: int) -> bytes:
    """Build command 0x0E: RGB / IC wire order (1=RGB..6=BGR)."""
    return bytes((CMD_IC_ORDER, _clamp_byte(order_id, 1, 6)))


def build_ic_length_cmd(count: int) -> bytes:
    """Build command 0x0F: Addressable IC / pixel count (uint16 LE, 16-2048)."""
    clamped = max(IC_COUNT_MIN, min(IC_COUNT_MAX, int(count)))
    return bytes((CMD_IC_LENGTH, clamped & 0xFF, (clamped >> 8) & 0xFF))


def build_open_phone_mic_cmd() -> bytes:
    """Build command 0x11: Enter phone microphone / music streaming mode."""
    return bytes((CMD_OPEN_PHONE_MIC, 0x04))


def build_recorder_frame_cmd(
    red: int, green: int, blue: int, volume: int, effect: int
) -> bytes:
    """Build command 0x10: Phone mic / music reactive RGB + volume frame."""
    return bytes(
        (
            CMD_RECORDER_FRAME,
            _clamp_byte(red),
            _clamp_byte(green),
            _clamp_byte(blue),
            0x00,
            0x00,
            _clamp_byte(volume),
            _clamp_byte(effect, 0, 3),
        )
    )


def build_motor_cmd(enabled: bool, speed: int) -> bytes:
    """Build command 0x15: Sphere projector motor power & speed (0-100)."""
    return bytes((CMD_MOTOR, 0x01 if enabled else 0x00, 0x00, _clamp_byte(speed, 0, 100)))


def build_laser_cmd(enabled: bool, speed: int) -> bytes:
    """Build command 0x17: Sphere projector star laser power & speed (0-100)."""
    return bytes(
        (CMD_LASER, 0x01 if enabled else 0x00, 0x00, _clamp_byte(speed, 0, 100), 0x64)
    )


def scale_ha_brightness_to_device(brightness: int, max_value: int = 100) -> int:
    """Scale Home Assistant brightness (0-255) to device range (0-100 or 0-255)."""
    clamped = _clamp_byte(brightness, 0, 255)
    if clamped == 0:
        return 0
    if max_value == 255:
        return clamped
    return max(1, min(max_value, round(clamped * max_value / 255)))
