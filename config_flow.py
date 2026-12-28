"""Config flow for the VC-BLELIGHT integration."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.device_registry import format_mac

from .const import (
    CONF_BRIGHTNESS_MAX,
    CONF_DEVICE_GROUP,
    CONF_DEVICE_PROFILE,
    CONF_DEVICE_TYPE,
    DEFAULT_BRIGHTNESS_MAX,
    DEFAULT_NAME,
    DOMAIN,
    PROFILE_AUTO,
    VALID_PROFILES,
)
from .protocol import (
    LOCAL_NAME_PREFIX,
    MANUFACTURER_ID,
    SCAN_SERVICE_UUID,
    parse_manufacturer_metadata,
)

_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$")


def _normalize_mac(raw: str) -> str | None:
    cleaned = raw.strip()
    if not _MAC_RE.match(cleaned):
        return None
    return cleaned.replace("-", ":").upper()


def _is_vc_blelight(discovery_info: BluetoothServiceInfoBleak) -> bool:
    if discovery_info.name and discovery_info.name.upper().startswith(
        LOCAL_NAME_PREFIX
    ):
        return True
    if (
        SCAN_SERVICE_UUID in [u.lower() for u in discovery_info.service_uuids]
        and MANUFACTURER_ID in discovery_info.manufacturer_data
    ):
        return True
    return False


def _friendly_name(discovery_info: BluetoothServiceInfoBleak) -> str:
    mac_suffix = discovery_info.address.replace(":", "")[-4:].upper()
    if discovery_info.name and discovery_info.name.upper().startswith(
        LOCAL_NAME_PREFIX
    ):
        return f"{discovery_info.name} ({mac_suffix})"
    if discovery_info.name:
        return f"{discovery_info.name} ({mac_suffix})"
    return f"{DEFAULT_NAME} {mac_suffix}"


class VCBleLightConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for VC-BLELIGHT."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_devices: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        """Handle a Bluetooth discovery flow."""
        await self.async_set_unique_id(format_mac(discovery_info.address))
        self._abort_if_unique_id_configured()

        self._discovery_info = discovery_info
        name = _friendly_name(discovery_info)
        self.context["title_placeholders"] = {"name": name}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm Bluetooth discovery."""
        assert self._discovery_info is not None
        discovery_info = self._discovery_info
        name = _friendly_name(discovery_info)

        if user_input is not None:
            group, dev_type = parse_manufacturer_metadata(
                discovery_info.manufacturer_data
            )
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or name,
                data={
                    CONF_ADDRESS: discovery_info.address.upper(),
                    CONF_NAME: user_input.get(CONF_NAME) or name,
                    CONF_DEVICE_GROUP: group,
                    CONF_DEVICE_TYPE: dev_type,
                },
            )

        return self.async_show_form(
            step_id="bluetooth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_NAME, default=name): str,
                }
            ),
            description_placeholders={"name": name},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle user-initiated setup: select discovered device or enter MAC."""
        errors: dict[str, str] = {}

        if user_input is not None:
            address_input = user_input[CONF_ADDRESS]
            if address_input == "__manual__":
                return await self.async_step_manual()

            info = self._discovered_devices.get(address_input)
            if info is not None:
                await self.async_set_unique_id(
                    format_mac(info.address), raise_on_progress=False
                )
                self._abort_if_unique_id_configured()
                group, dev_type = parse_manufacturer_metadata(info.manufacturer_data)
                name = user_input.get(CONF_NAME) or _friendly_name(info)
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_ADDRESS: info.address.upper(),
                        CONF_NAME: name,
                        CONF_DEVICE_GROUP: group,
                        CONF_DEVICE_TYPE: dev_type,
                    },
                )

            normalized = _normalize_mac(address_input)
            if normalized is None:
                errors[CONF_ADDRESS] = "invalid_mac"
            else:
                await self.async_set_unique_id(
                    format_mac(normalized), raise_on_progress=False
                )
                self._abort_if_unique_id_configured()
                name = user_input.get(CONF_NAME) or (
                    f"{DEFAULT_NAME} {normalized.replace(':', '')[-4:]}"
                )
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_ADDRESS: normalized,
                        CONF_NAME: name,
                        CONF_DEVICE_GROUP: None,
                        CONF_DEVICE_TYPE: None,
                    },
                )

        current_ids = self._async_current_ids()
        for info in async_discovered_service_info(self.hass, connectable=True):
            unique_id = format_mac(info.address)
            if unique_id in current_ids or info.address.upper() in self._discovered_devices:
                continue
            if _is_vc_blelight(info):
                self._discovered_devices[info.address.upper()] = info

        if not self._discovered_devices:
            return await self.async_step_manual()

        options: dict[str, str] = {
            addr: f"{_friendly_name(info)} [{addr}]"
            for addr, info in self._discovered_devices.items()
        }
        options["__manual__"] = "Enter MAC address manually..."

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(options),
                    vol.Optional(CONF_NAME): str,
                }
            ),
            errors=errors,
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle manual MAC address entry."""
        errors: dict[str, str] = {}

        if user_input is not None:
            normalized = _normalize_mac(user_input[CONF_ADDRESS])
            if normalized is None:
                errors[CONF_ADDRESS] = "invalid_mac"
            else:
                await self.async_set_unique_id(
                    format_mac(normalized), raise_on_progress=False
                )
                self._abort_if_unique_id_configured()
                name = user_input.get(CONF_NAME) or (
                    f"{DEFAULT_NAME} {normalized.replace(':', '')[-4:]}"
                )
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_ADDRESS: normalized,
                        CONF_NAME: name,
                        CONF_DEVICE_GROUP: None,
                        CONF_DEVICE_TYPE: None,
                    },
                    options={
                        CONF_DEVICE_PROFILE: user_input.get(
                            CONF_DEVICE_PROFILE, PROFILE_AUTO
                        ),
                        CONF_BRIGHTNESS_MAX: int(
                            user_input.get(CONF_BRIGHTNESS_MAX, DEFAULT_BRIGHTNESS_MAX)
                        ),
                    },
                )

        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): str,
                    vol.Optional(CONF_NAME): str,
                    vol.Optional(CONF_DEVICE_PROFILE, default=PROFILE_AUTO): vol.In(
                        VALID_PROFILES
                    ),
                    vol.Optional(
                        CONF_BRIGHTNESS_MAX, default=str(DEFAULT_BRIGHTNESS_MAX)
                    ): vol.In(["100", "255"]),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> VCBleLightOptionsFlow:
        """Create the options flow handler."""
        return VCBleLightOptionsFlow()


class VCBleLightOptionsFlow(config_entries.OptionsFlow):
    """Handle options for VC-BLELIGHT."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage device profile and brightness scaling options."""
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    CONF_DEVICE_PROFILE: user_input[CONF_DEVICE_PROFILE],
                    CONF_BRIGHTNESS_MAX: int(user_input[CONF_BRIGHTNESS_MAX]),
                },
            )

        current_profile = self.config_entry.options.get(
            CONF_DEVICE_PROFILE, PROFILE_AUTO
        )
        current_brt_max = str(
            self.config_entry.options.get(CONF_BRIGHTNESS_MAX, DEFAULT_BRIGHTNESS_MAX)
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_PROFILE, default=current_profile): vol.In(
                        VALID_PROFILES
                    ),
                    vol.Required(CONF_BRIGHTNESS_MAX, default=current_brt_max): vol.In(
                        ["100", "255"]
                    ),
                }
            ),
        )
