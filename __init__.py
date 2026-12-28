"""The VC-BLELIGHT custom integration."""

from __future__ import annotations

import logging

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback

from .const import (
    CONF_BRIGHTNESS_MAX,
    CONF_DEVICE_GROUP,
    CONF_DEVICE_PROFILE,
    CONF_DEVICE_TYPE,
    DEFAULT_BRIGHTNESS_MAX,
    DEFAULT_NAME,
    DOMAIN,
    PLATFORMS,
    PROFILE_AUTO,
)
from .device import VCBleLightClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up VC-BLELIGHT from a config entry."""
    address: str = entry.data[CONF_ADDRESS].upper()
    name: str = entry.data.get(CONF_NAME, DEFAULT_NAME)
    device_group: int | None = entry.data.get(CONF_DEVICE_GROUP)
    device_type: int | None = entry.data.get(CONF_DEVICE_TYPE)
    device_profile: str = entry.options.get(CONF_DEVICE_PROFILE, PROFILE_AUTO)
    brightness_max: int = int(
        entry.options.get(CONF_BRIGHTNESS_MAX, DEFAULT_BRIGHTNESS_MAX)
    )

    client = VCBleLightClient(
        hass=hass,
        address=address,
        name=name,
        device_group=device_group,
        device_type=device_type,
        device_profile=device_profile,
        brightness_max=brightness_max,
    )

    # Seed manufacturer metadata immediately if HA already sees the device
    if service_info := bluetooth.async_last_service_info(
        hass, address, connectable=True
    ):
        client.update_from_advertisement(service_info)

    @callback
    def _async_adv_callback(
        service_info: BluetoothServiceInfoBleak,
        change: BluetoothChange,
    ) -> None:
        client.update_from_advertisement(service_info)

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            _async_adv_callback,
            BluetoothCallbackMatcher(address=address, connectable=True),
            BluetoothScanningMode.PASSIVE,
        )
    )

    async def _async_stop(_event: Event) -> None:
        await client.async_disconnect()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop)
    )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = client
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a VC-BLELIGHT config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        client: VCBleLightClient | None = hass.data.get(DOMAIN, {}).pop(
            entry.entry_id, None
        )
        if client is not None:
            await client.async_disconnect()
    return unload_ok
