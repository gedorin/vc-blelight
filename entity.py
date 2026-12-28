"""Base entity class for VC-BLELIGHT entities."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .device import VCBleLightClient
from .protocol import GROUP_NAMES, TYPE_NAMES


class VCBleLightBaseEntity(Entity):
    """Shared base entity grouping all controls under a single HA device."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_assumed_state = True

    def __init__(self, client: VCBleLightClient, unique_suffix: str) -> None:
        self._client = client
        mac = dr.format_mac(client.address)
        self._attr_unique_id = f"{mac}_{unique_suffix}"
        group_label = (
            GROUP_NAMES.get(client.device_group, f"Group {client.device_group}")
            if client.device_group is not None
            else "BLE LED Controller"
        )
        type_label = (
            TYPE_NAMES.get(client.device_type)
            if client.device_type is not None
            else None
        )
        model = f"{group_label} {type_label}" if type_label else group_label
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            connections={(dr.CONNECTION_BLUETOOTH, client.address)},
            name=client.name,
            manufacturer="Raingel / DoHome",
            model=model,
        )

    @property
    def available(self) -> bool:
        """Return True when the device is reachable via Home Assistant Bluetooth."""
        return self._client.available

    async def async_added_to_hass(self) -> None:
        """Subscribe to local state updates from the BLE client."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._client.register_callback(self.async_write_ha_state)
        )
