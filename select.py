"""Select platform for VC-BLELIGHT music modes, color presets, and wire order."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, MUSIC_OFF
from .device import VCBleLightClient
from .entity import VCBleLightBaseEntity
from .protocol import WIRE_ORDERS


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up VC-BLELIGHT select entities."""
    client: VCBleLightClient = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            VCBleLightMusicModeSelect(client),
            VCBleLightColorPresetSelect(client),
            VCBleLightWireOrderSelect(client),
        ]
    )


class VCBleLightMusicModeSelect(VCBleLightBaseEntity, SelectEntity, RestoreEntity):
    """Device microphone / music reactive mode selector (command 0x04)."""

    _attr_translation_key = "music_mode"
    _attr_icon = "mdi:music-note"

    def __init__(self, client: VCBleLightClient) -> None:
        super().__init__(client, "music_mode")

    @property
    def options(self) -> list[str]:
        return [MUSIC_OFF, *self._client.music_modes.keys()]

    @property
    def current_option(self) -> str:
        if self._client.music_mode in self.options:
            return self._client.music_mode
        return MUSIC_OFF

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in self.options:
            self._client.music_mode = last_state.state

    async def async_select_option(self, option: str) -> None:
        await self._client.async_set_music_mode(option)


class VCBleLightColorPresetSelect(VCBleLightBaseEntity, SelectEntity, RestoreEntity):
    """Color palette preset selector for built-in scenes (command 0x07)."""

    _attr_translation_key = "effect_color_preset"
    _attr_icon = "mdi:palette-swatch"

    def __init__(self, client: VCBleLightClient) -> None:
        super().__init__(client, "effect_color_preset")

    @property
    def options(self) -> list[str]:
        return list(self._client.color_presets.keys())

    @property
    def current_option(self) -> str:
        if self._client.color_preset in self.options:
            return self._client.color_preset
        return self.options[0]

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in self.options:
            self._client.color_preset = last_state.state

    async def async_select_option(self, option: str) -> None:
        await self._client.async_set_color_preset(option)


class VCBleLightWireOrderSelect(VCBleLightBaseEntity, SelectEntity, RestoreEntity):
    """RGB / IC channel wire order selector (command 0x0E)."""

    _attr_translation_key = "wire_order"
    _attr_icon = "mdi:swap-horizontal"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = list(WIRE_ORDERS.keys())

    def __init__(self, client: VCBleLightClient) -> None:
        super().__init__(client, "wire_order")

    @property
    def current_option(self) -> str:
        return self._client.wire_order

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in WIRE_ORDERS:
            self._client.wire_order = last_state.state

    async def async_select_option(self, option: str) -> None:
        order_id = WIRE_ORDERS[option]
        await self._client.async_set_wire_order(option, order_id)
