"""BLE client and optimistic state manager for VC-BLELIGHT devices."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging
import sys
from typing import Any

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    BleakNotFoundError,
    close_stale_connections_by_address,
    establish_connection,
)

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import (
    DEFAULT_BRIGHTNESS_MAX,
    DEFAULT_IC_COUNT,
    DEFAULT_SENSITIVITY,
    DEFAULT_SPEED,
    DEFAULT_TIMER_MINUTES,
    EFFECT_NONE,
    IDLE_DISCONNECT_SECONDS,
    MUSIC_OFF,
)
from .protocol import (
    CCT_GROUPS,
    DEFAULT_MAGIC_PRESET,
    DEFAULT_RGB_PRESET,
    DEFAULT_SPHERE_PRESET,
    GROUP_SPHERE,
    WHITE_GROUPS,
    WRITE_CHAR_UUID,
    build_brightness_cmd,
    build_cct_cmd,
    build_datetime_cmd,
    build_delay_cmd,
    build_device_mic_cmd,
    build_effect_cmd,
    build_ic_length_cmd,
    build_ic_order_cmd,
    build_laser_cmd,
    build_motor_cmd,
    build_power_cmd,
    build_rgb_cmd,
    build_white_cmd,
    get_color_presets_for_profile,
    get_effects_for_profile,
    get_music_modes_for_profile,
    parse_manufacturer_metadata,
    resolve_profile,
    scale_ha_brightness_to_device,
)

_LOGGER = logging.getLogger(__name__)


def _get_bluez_adapter_path(ble_device: BLEDevice) -> str | None:
    """Extract the BlueZ D-Bus adapter path (e.g. /org/bluez/hci0) from a BLEDevice."""
    details = ble_device.details
    if isinstance(details, dict):
        dev_path = details.get("path")
        if isinstance(dev_path, str) and dev_path.startswith("/org/bluez/"):
            parts = dev_path.split("/")
            if len(parts) >= 4 and parts[3]:
                return "/".join(parts[:4])
    return None


class VCBleLightClient:
    """Manages BLE connectivity, command serialization, and state for one lamp."""

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        name: str,
        device_group: int | None = None,
        device_type: int | None = None,
        device_profile: str = "auto",
        brightness_max: int = DEFAULT_BRIGHTNESS_MAX,
    ) -> None:
        self.hass = hass
        self.address = address.upper()
        self.name = name
        self._device_group = device_group
        self._device_type = device_type
        self._device_profile = device_profile
        self._brightness_max = brightness_max

        self._client: BleakClientWithServiceCache | None = None
        self._write_response = False
        self._operation_lock = asyncio.Lock()
        self._callbacks: list[Callable[[], None]] = []
        self._idle_timer: asyncio.TimerHandle | None = None
        self._last_activity: float = 0.0
        self._synced_clock_this_conn = False

        # Optimistic state (device does not send GATT notifications in the app)
        self.is_on: bool = False
        self.brightness: int = 255
        self.rgb_color: tuple[int, int, int] = (255, 255, 255)
        self.effect: str = EFFECT_NONE
        self.effect_speed: int = DEFAULT_SPEED
        self.music_mode: str = MUSIC_OFF
        self.music_sensitivity: int = DEFAULT_SENSITIVITY
        self.timer_enabled: bool = False
        self.timer_minutes: int = DEFAULT_TIMER_MINUTES
        self.wire_order: str = "RGB"
        self.ic_count: int = DEFAULT_IC_COUNT
        self.white_level: int = 0
        self.cct_level: int = 128
        self.motor_on: bool = False
        self.motor_speed: int = DEFAULT_SPEED
        self.laser_on: bool = False
        self.laser_speed: int = DEFAULT_SPEED

        self.color_preset: str = self._default_preset()

    def _default_preset(self) -> str:
        profile = self.effective_profile
        if profile == "magic":
            return DEFAULT_MAGIC_PRESET
        if profile == "sphere":
            return DEFAULT_SPHERE_PRESET
        return DEFAULT_RGB_PRESET

    @property
    def device_group(self) -> int | None:
        return self._device_group

    @property
    def device_type(self) -> int | None:
        return self._device_type

    @property
    def effective_profile(self) -> str:
        return resolve_profile(self._device_profile, self._device_group)

    @property
    def supports_white(self) -> bool:
        return self._device_group in WHITE_GROUPS

    @property
    def supports_cct(self) -> bool:
        return self._device_group in CCT_GROUPS

    @property
    def supports_ic_count(self) -> bool:
        return self._device_group is None or self.effective_profile == "magic"

    @property
    def supports_sphere(self) -> bool:
        return self._device_group == GROUP_SPHERE or self._device_profile == "sphere"

    @property
    def effects(self):
        return get_effects_for_profile(self.effective_profile)

    @property
    def color_presets(self):
        return get_color_presets_for_profile(self.effective_profile)

    @property
    def music_modes(self) -> dict[str, int]:
        return get_music_modes_for_profile(self.effective_profile)

    @property
    def available(self) -> bool:
        if self._client is not None and self._client.is_connected:
            return True
        return (
            bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            is not None
        )

    @callback
    def register_callback(self, cb: Callable[[], None]) -> Callable[[], None]:
        """Register state-change callback and return an unsubscribe function."""
        self._callbacks.append(cb)

        def _remove() -> None:
            if cb in self._callbacks:
                self._callbacks.remove(cb)

        return _remove

    @callback
    def _notify_callbacks(self) -> None:
        for cb in list(self._callbacks):
            cb()

    @callback
    def update_from_advertisement(
        self, service_info: bluetooth.BluetoothServiceInfoBleak
    ) -> None:
        """Update manufacturer metadata from live connectable advertisements."""
        _LOGGER.debug(
            "Advertisement for %s via %s (RSSI=%s, connectable=%s, mfg=%s)",
            self.address,
            service_info.source,
            service_info.rssi,
            service_info.connectable,
            {k: v.hex() for k, v in service_info.manufacturer_data.items()},
        )
        group, dev_type = parse_manufacturer_metadata(service_info.manufacturer_data)
        if group is not None:
            self._device_group = group
        if dev_type is not None:
            self._device_type = dev_type
        self._notify_callbacks()

    def _get_ble_device(self) -> BLEDevice | None:
        return bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )

    @callback
    def _cancel_idle_timer(self) -> None:
        if self._idle_timer is not None:
            self._idle_timer.cancel()
            self._idle_timer = None

    @callback
    def _reset_idle_timer(self) -> None:
        self._cancel_idle_timer()
        self._last_activity = self.hass.loop.time()
        self._idle_timer = self.hass.loop.call_later(
            IDLE_DISCONNECT_SECONDS, self._on_idle_timeout
        )

    @callback
    def _on_idle_timeout(self) -> None:
        self._idle_timer = None
        if self._client is None:
            return
        elapsed = self.hass.loop.time() - self._last_activity
        if elapsed < IDLE_DISCONNECT_SECONDS:
            self._idle_timer = self.hass.loop.call_later(
                IDLE_DISCONNECT_SECONDS - elapsed, self._on_idle_timeout
            )
            return
        self.hass.async_create_task(self._async_disconnect_if_idle())

    async def _async_disconnect_if_idle(self) -> None:
        async with self._operation_lock:
            if self._client is None:
                return
            if self.hass.loop.time() - self._last_activity < IDLE_DISCONNECT_SECONDS:
                return
            _LOGGER.debug(
                "Disconnecting idle BLE connection to %s (%s) to free adapter slot",
                self.name,
                self.address,
            )
            client = self._client
            self._client = None
            self._synced_clock_this_conn = False
            await self._safe_disconnect(client)

    def _on_disconnect(self, client: BleakClient) -> None:
        _LOGGER.debug("%s (%s) disconnected", self.name, self.address)
        if self._client is client:
            self._client = None
        self._cancel_idle_timer()
        self._synced_clock_this_conn = False
        self._notify_callbacks()

    async def _async_force_bluez_le_connect(self, ble_device: BLEDevice) -> None:
        """Force BlueZ to establish an LE bearer via Adapter1.ConnectDevice.

        Dual-mode chips (classic BREDR + LE on the same public MAC) can cause
        BlueZ's Device1.Connect() to attempt BREDR and fail with
        org.bluez.Error.BREDR.ProfileUnavailable. Calling ConnectDevice with an
        explicit LE AddressType forces BlueZ onto the LE bearer.
        """
        if not sys.platform.startswith("linux"):
            return

        adapter_path = _get_bluez_adapter_path(ble_device)
        if adapter_path is None:
            return

        try:
            from dbus_fast import BusType, Message, MessageType, Variant
            from dbus_fast.aio import MessageBus
        except ImportError:
            _LOGGER.debug("dbus_fast not available; skipping BlueZ ConnectDevice")
            return

        bus: MessageBus | None = None
        try:
            bus = await asyncio.wait_for(
                MessageBus(bus_type=BusType.SYSTEM).connect(),
                timeout=5.0,
            )
            for address_type in ("public", "random"):
                msg = Message(
                    destination="org.bluez",
                    path=adapter_path,
                    interface="org.bluez.Adapter1",
                    member="ConnectDevice",
                    signature="a{sv}",
                    body=[
                        {
                            "Address": Variant("s", self.address),
                            "AddressType": Variant("s", address_type),
                        }
                    ],
                )
                try:
                    reply = await asyncio.wait_for(bus.call(msg), timeout=10.0)
                except (TimeoutError, OSError) as err:
                    _LOGGER.debug(
                        "BlueZ ConnectDevice (%s) failed for %s on %s: %s",
                        address_type,
                        self.address,
                        adapter_path,
                        err,
                    )
                    continue

                if reply.message_type == MessageType.METHOD_RETURN:
                    _LOGGER.debug(
                        "BlueZ ConnectDevice (%s) succeeded for %s on %s: %s",
                        address_type,
                        self.address,
                        adapter_path,
                        reply.body,
                    )
                    return

                _LOGGER.debug(
                    "BlueZ ConnectDevice (%s) rejected for %s on %s: %s %s",
                    address_type,
                    self.address,
                    adapter_path,
                    reply.error_name,
                    reply.body,
                )
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug(
                "BlueZ ConnectDevice helper error for %s: %s",
                self.address,
                err,
            )
        finally:
            if bus is not None:
                bus.disconnect()

    async def _ensure_connected_locked(self) -> BleakClientWithServiceCache:
        """Ensure an active BLE GATT connection (caller must hold _operation_lock)."""
        if self._client is not None and self._client.is_connected:
            return self._client

        ble_device = self._get_ble_device()
        if ble_device is None:
            raise HomeAssistantError(
                f"Device {self.name} ({self.address}) is not currently reachable as a "
                "connectable Bluetooth device"
            )

        _LOGGER.debug(
            "Connecting to %s (%s) via BLEDevice %s",
            self.name,
            self.address,
            ble_device,
        )
        await close_stale_connections_by_address(self.address)
        await self._async_force_bluez_le_connect(ble_device)
        try:
            client = await establish_connection(
                BleakClientWithServiceCache,
                ble_device,
                self.name,
                disconnected_callback=self._on_disconnect,
                use_services_cache=False,
                max_attempts=3,
                pair=False,
            )
        except (BleakNotFoundError, BleakError, TimeoutError) as err:
            raise HomeAssistantError(
                f"Failed to connect to {self.name} ({self.address}): {err}"
            ) from err

        characteristic = client.services.get_characteristic(WRITE_CHAR_UUID)
        if characteristic is None:
            await self._safe_disconnect(client)
            raise HomeAssistantError(
                f"Write characteristic {WRITE_CHAR_UUID} not found on {self.address}"
            )

        # Official app writes with WRITE_TYPE_NO_RESPONSE (1)
        self._write_response = (
            "write-without-response" not in characteristic.properties
            and "write" in characteristic.properties
        )
        _LOGGER.debug(
            "Connected to %s; %s properties=%s, response=%s",
            self.address,
            WRITE_CHAR_UUID,
            characteristic.properties,
            self._write_response,
        )
        self._client = client
        self._synced_clock_this_conn = False
        self._reset_idle_timer()

        # Mirror StripManager.onDeviceReady: sync device clock (best effort)
        try:
            await client.write_gatt_char(
                WRITE_CHAR_UUID, build_datetime_cmd(), response=self._write_response
            )
            self._synced_clock_this_conn = True
        except (BleakError, TimeoutError) as err:
            _LOGGER.debug("Clock sync failed for %s: %s", self.address, err)

        return client

    async def _safe_disconnect(self, client: BleakClientWithServiceCache | None) -> None:
        if client is None:
            return
        try:
            if client.is_connected:
                await client.disconnect()
        except (BleakError, TimeoutError) as err:
            _LOGGER.debug("Error disconnecting %s: %s", self.address, err)

    async def async_disconnect(self) -> None:
        """Close the BLE connection cleanly."""
        self._cancel_idle_timer()
        async with self._operation_lock:
            client = self._client
            self._client = None
            self._synced_clock_this_conn = False
            await self._safe_disconnect(client)

    async def async_send(self, *commands: bytes) -> None:
        """Send one or more raw command frames sequentially."""
        async with self._operation_lock:
            reused_connection = (
                self._client is not None and self._client.is_connected
            )
            client = await self._ensure_connected_locked()
            try:
                for idx, cmd in enumerate(commands):
                    _LOGGER.debug(
                        "%s -> %s (response=%s)",
                        self.address,
                        cmd.hex(" ").upper(),
                        self._write_response,
                    )
                    await client.write_gatt_char(
                        WRITE_CHAR_UUID,
                        cmd,
                        response=self._write_response,
                    )
                    if idx < len(commands) - 1:
                        await asyncio.sleep(0.05)
                self._reset_idle_timer()
                return
            except (BleakError, TimeoutError) as err:
                old_client = self._client
                self._client = None
                self._cancel_idle_timer()
                await self._safe_disconnect(old_client)
                if not reused_connection:
                    self._notify_callbacks()
                    raise HomeAssistantError(
                        f"BLE write failed for {self.name} ({self.address}): {err}"
                    ) from err
                _LOGGER.debug(
                    "Stale BLE connection for %s during write (%s); reconnecting once",
                    self.address,
                    err,
                )

            # Retry once only when writing failed on a previously open connection
            client = await self._ensure_connected_locked()
            try:
                for idx, cmd in enumerate(commands):
                    _LOGGER.debug(
                        "%s -> %s (retry, response=%s)",
                        self.address,
                        cmd.hex(" ").upper(),
                        self._write_response,
                    )
                    await client.write_gatt_char(
                        WRITE_CHAR_UUID,
                        cmd,
                        response=self._write_response,
                    )
                    if idx < len(commands) - 1:
                        await asyncio.sleep(0.05)
                self._reset_idle_timer()
            except (BleakError, TimeoutError) as err:
                old_client = self._client
                self._client = None
                self._cancel_idle_timer()
                await self._safe_disconnect(old_client)
                self._notify_callbacks()
                raise HomeAssistantError(
                    f"BLE write failed for {self.name} ({self.address}): {err}"
                ) from err

    # ---- High-level control methods ----

    async def async_turn_on(
        self,
        *,
        brightness: int | None = None,
        rgb_color: tuple[int, int, int] | None = None,
        effect: str | None = None,
    ) -> None:
        """Turn the light on and apply optional brightness, color, or effect."""
        cmds: list[bytes] = []
        was_off = not self.is_on

        target_brightness = self.brightness if brightness is None else brightness
        dev_brightness = scale_ha_brightness_to_device(
            target_brightness, self._brightness_max
        )
        effect_brightness = scale_ha_brightness_to_device(target_brightness, 100)

        if was_off:
            cmds.append(build_power_cmd(True))

        new_effect = self.effect
        new_rgb = self.rgb_color
        new_music = self.music_mode

        if effect is not None:
            if effect == EFFECT_NONE:
                new_effect = EFFECT_NONE
                target_rgb = rgb_color if rgb_color is not None else self.rgb_color
                new_rgb = target_rgb
                cmds.append(build_rgb_cmd(*target_rgb))
                cmds.append(build_brightness_cmd(dev_brightness, self._brightness_max))
            else:
                eff_def = self.effects.get(effect)
                if eff_def is None:
                    raise HomeAssistantError(f"Unsupported effect: {effect}")
                new_effect = effect
                new_music = MUSIC_OFF
                cmds.append(
                    build_effect_cmd(
                        eff_def,
                        self.effect_speed,
                        effect_brightness,
                        self.color_preset,
                    )
                )
        elif rgb_color is not None:
            new_effect = EFFECT_NONE
            new_music = MUSIC_OFF
            new_rgb = rgb_color
            cmds.append(build_rgb_cmd(*rgb_color))
            if brightness is not None:
                cmds.append(build_brightness_cmd(dev_brightness, self._brightness_max))
        elif brightness is not None:
            if self.effect != EFFECT_NONE and self.effect in self.effects:
                cmds.append(
                    build_effect_cmd(
                        self.effects[self.effect],
                        self.effect_speed,
                        effect_brightness,
                        self.color_preset,
                    )
                )
            else:
                cmds.append(build_brightness_cmd(dev_brightness, self._brightness_max))

        await self.async_send(*cmds)

        self.is_on = True
        self.brightness = target_brightness
        self.rgb_color = new_rgb
        self.effect = new_effect
        self.music_mode = new_music
        self._notify_callbacks()

    async def async_turn_off(self) -> None:
        """Turn the light off."""
        await self.async_send(build_power_cmd(False))
        self.is_on = False
        self.music_mode = MUSIC_OFF
        self._notify_callbacks()

    async def async_set_effect_speed(self, speed: int) -> None:
        """Update effect speed (0-100) and re-send active effect if running."""
        clamped = max(1, min(100, int(speed)))
        self.effect_speed = clamped
        if self.is_on and self.effect != EFFECT_NONE and self.effect in self.effects:
            eff_brt = scale_ha_brightness_to_device(self.brightness, 100)
            await self.async_send(
                build_effect_cmd(
                    self.effects[self.effect], clamped, eff_brt, self.color_preset
                )
            )
        self._notify_callbacks()

    async def async_set_color_preset(self, preset_name: str) -> None:
        """Update scene color palette preset and re-send active effect if running."""
        self.color_preset = preset_name
        if self.is_on and self.effect != EFFECT_NONE and self.effect in self.effects:
            eff_brt = scale_ha_brightness_to_device(self.brightness, 100)
            await self.async_send(
                build_effect_cmd(
                    self.effects[self.effect],
                    self.effect_speed,
                    eff_brt,
                    preset_name,
                )
            )
        self._notify_callbacks()

    async def async_set_music_mode(self, mode_name: str) -> None:
        """Select device microphone music mode or exit back to solid color."""
        if mode_name == MUSIC_OFF:
            self.music_mode = MUSIC_OFF
            if self.is_on:
                await self.async_send(build_rgb_cmd(*self.rgb_color))
            self._notify_callbacks()
            return

        mode_id = self.music_modes.get(mode_name)
        if mode_id is None:
            raise HomeAssistantError(f"Unsupported music mode: {mode_name}")

        cmds: list[bytes] = []
        if not self.is_on:
            cmds.append(build_power_cmd(True))
        cmds.append(build_device_mic_cmd(mode_id, self.music_sensitivity))
        await self.async_send(*cmds)

        self.is_on = True
        self.effect = EFFECT_NONE
        self.music_mode = mode_name
        self._notify_callbacks()

    async def async_set_music_sensitivity(self, sensitivity: int) -> None:
        """Update device microphone sensitivity (0-100)."""
        clamped = max(0, min(100, int(sensitivity)))
        self.music_sensitivity = clamped
        if self.music_mode != MUSIC_OFF and self.music_mode in self.music_modes:
            await self.async_send(
                build_device_mic_cmd(self.music_modes[self.music_mode], clamped)
            )
        self._notify_callbacks()

    async def async_set_timer_minutes(self, minutes: int) -> None:
        """Update countdown timer duration (0 disables)."""
        clamped = max(0, min(1439, int(minutes)))
        self.timer_minutes = clamped
        if clamped == 0:
            await self.async_send(build_delay_cmd(False, 0))
            self.timer_enabled = False
        elif self.timer_enabled:
            await self.async_send(build_delay_cmd(True, clamped))
        self._notify_callbacks()

    async def async_set_timer_enabled(self, enabled: bool) -> None:
        """Enable or disable the countdown delay timer."""
        minutes = self.timer_minutes
        if enabled and minutes == 0:
            minutes = DEFAULT_TIMER_MINUTES
        await self.async_send(build_delay_cmd(enabled, minutes if enabled else 0))
        self.timer_enabled = enabled
        if enabled:
            self.timer_minutes = minutes
        self._notify_callbacks()

    async def async_set_wire_order(self, order_name: str, order_id: int) -> None:
        """Set RGB / IC wire order (command 0x0E)."""
        await self.async_send(build_ic_order_cmd(order_id))
        self.wire_order = order_name
        self._notify_callbacks()

    async def async_set_ic_count(self, count: int) -> None:
        """Set addressable IC pixel count (command 0x0F, 16-2048)."""
        clamped = max(16, min(2048, int(count)))
        await self.async_send(build_ic_length_cmd(clamped))
        self.ic_count = clamped
        self._notify_callbacks()

    async def async_set_white_level(self, level: int) -> None:
        """Set dedicated white channel (command 0x03 W byte, flag=0x01)."""
        clamped = max(0, min(255, int(level)))
        cmds: list[bytes] = []
        if not self.is_on and clamped > 0:
            cmds.append(build_power_cmd(True))
        cmds.append(build_white_cmd(clamped))
        await self.async_send(*cmds)
        if clamped > 0:
            self.is_on = True
        self.effect = EFFECT_NONE
        self.music_mode = MUSIC_OFF
        self.white_level = clamped
        self._notify_callbacks()

    async def async_set_cct_level(self, level: int) -> None:
        """Set CCT channel (command 0x03 C byte, 0=warm..255=cool, flag=0x01)."""
        clamped = max(0, min(255, int(level)))
        cmds: list[bytes] = []
        if not self.is_on:
            cmds.append(build_power_cmd(True))
        cmds.append(build_cct_cmd(clamped))
        await self.async_send(*cmds)
        self.is_on = True
        self.effect = EFFECT_NONE
        self.music_mode = MUSIC_OFF
        self.cct_level = clamped
        self._notify_callbacks()

    async def async_set_motor(self, enabled: bool, speed: int | None = None) -> None:
        """Control sphere projector motor (command 0x15)."""
        target_speed = self.motor_speed if speed is None else max(0, min(100, int(speed)))
        await self.async_send(build_motor_cmd(enabled, target_speed))
        self.motor_on = enabled
        self.motor_speed = target_speed
        self._notify_callbacks()

    async def async_set_laser(self, enabled: bool, speed: int | None = None) -> None:
        """Control sphere projector star laser (command 0x17)."""
        target_speed = self.laser_speed if speed is None else max(0, min(100, int(speed)))
        await self.async_send(build_laser_cmd(enabled, target_speed))
        self.laser_on = enabled
        self.laser_speed = target_speed
        self._notify_callbacks()

    def get_snapshot(self) -> dict[str, Any]:
        """Return lightweight state dictionary for diagnostics/debugging."""
        return {
            "address": self.address,
            "profile": self.effective_profile,
            "device_group": self._device_group,
            "device_type": self._device_type,
            "is_on": self.is_on,
            "brightness": self.brightness,
            "rgb_color": self.rgb_color,
            "effect": self.effect,
            "effect_speed": self.effect_speed,
            "color_preset": self.color_preset,
            "music_mode": self.music_mode,
            "music_sensitivity": self.music_sensitivity,
            "timer_enabled": self.timer_enabled,
            "timer_minutes": self.timer_minutes,
        }
