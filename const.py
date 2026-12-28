"""Constants for the VC-BLELIGHT integration."""

from __future__ import annotations

DOMAIN = "vc_blelight"

CONF_DEVICE_GROUP = "device_group"
CONF_DEVICE_TYPE = "device_type"
CONF_DEVICE_PROFILE = "device_profile"
CONF_BRIGHTNESS_MAX = "brightness_max"

PROFILE_AUTO = "auto"
PROFILE_RGB = "rgb"
PROFILE_MAGIC = "magic"
PROFILE_TWO_PATH = "two_path"
PROFILE_SPHERE = "sphere"

VALID_PROFILES = (
    PROFILE_AUTO,
    PROFILE_RGB,
    PROFILE_MAGIC,
    PROFILE_TWO_PATH,
    PROFILE_SPHERE,
)

DEFAULT_NAME = "VC-BLELIGHT"
DEFAULT_BRIGHTNESS_MAX = 100
DEFAULT_SPEED = 50
DEFAULT_SENSITIVITY = 50
DEFAULT_TIMER_MINUTES = 30
DEFAULT_IC_COUNT = 60
IDLE_DISCONNECT_SECONDS = 60

EFFECT_NONE = "None"
MUSIC_OFF = "Off"

PLATFORMS = ("light", "number", "select", "switch")

UPDATE_SIGNAL_FORMAT = f"{DOMAIN}_update_{{}}"
