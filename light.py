"""Light platform for the VC-BLELIGHT integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, EFFECT_NONE
from .device import VCBleLightClient
from .entity import VCBleLightBaseEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the VC-BLELIGHT light entity."""
    client: VCBleLightClient = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([VCBleLightEntity(client)])


class VCBleLightEntity(VCBleLightBaseEntity, LightEntity, RestoreEntity):
    """Representation of a VC-BLELIGHT BLE lamp or LED strip."""

    _attr_name = None
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_supported_features = LightEntityFeature.EFFECT

    def __init__(self, client: VCBleLightClient) -> None:
        super().__init__(client, "light")

    async def async_added_to_hass(self) -> None:
        """Restore last known optimistic state on startup."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is None:
            return
        self._client.is_on = last_state.state == "on"
        attrs = last_state.attributes
        if (brightness := attrs.get(ATTR_BRIGHTNESS)) is not None:
            try:
                self._client.brightness = max(1, min(255, int(brightness)))
            except (TypeError, ValueError):
                pass
        if (
            rgb := attrs.get(ATTR_RGB_COLOR)
        ) is not None and isinstance(rgb, (list, tuple)) and len(rgb) == 3:
            try:
                self._client.rgb_color = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
            except (TypeError, ValueError):
                pass
        if (effect := attrs.get(ATTR_EFFECT)) is not None and effect in (
            self.effect_list or []
        ):
            self._client.effect = effect

    @property
    def is_on(self) -> bool:
        return self._client.is_on

    @property
    def brightness(self) -> int:
        return self._client.brightness

    @property
    def rgb_color(self) -> tuple[int, int, int]:
        return self._client.rgb_color

    @property
    def effect_list(self) -> list[str]:
        return [EFFECT_NONE, *self._client.effects.keys()]

    @property
    def effect(self) -> str:
        return self._client.effect

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the light with optional brightness, RGB color, or effect."""
        brightness: int | None = kwargs.get(ATTR_BRIGHTNESS)
        rgb_color: tuple[int, int, int] | None = kwargs.get(ATTR_RGB_COLOR)
        effect: str | None = kwargs.get(ATTR_EFFECT)

        if rgb_color is not None:
            rgb_color = (int(rgb_color[0]), int(rgb_color[1]), int(rgb_color[2]))

        await self._client.async_turn_on(
            brightness=int(brightness) if brightness is not None else None,
            rgb_color=rgb_color,
            effect=effect,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the light."""
        await self._client.async_turn_off()
