"""Number platform for VC-BLELIGHT extra controls."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
from .device import VCBleLightClient
from .entity import VCBleLightBaseEntity
from .protocol import IC_COUNT_MAX, IC_COUNT_MIN


@dataclass(frozen=True, kw_only=True)
class VCBleLightNumberDescription(NumberEntityDescription):
    """Describes a VC-BLELIGHT number entity."""

    value_fn: Callable[[VCBleLightClient], int]
    restore_fn: Callable[[VCBleLightClient, int], None]
    set_fn: Callable[[VCBleLightClient, int], Awaitable[None]]
    supported_fn: Callable[[VCBleLightClient], bool] = lambda _client: True


NUMBER_DESCRIPTIONS: tuple[VCBleLightNumberDescription, ...] = (
    VCBleLightNumberDescription(
        key="effect_speed",
        translation_key="effect_speed",
        icon="mdi:speedometer",
        native_min_value=1,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.effect_speed,
        restore_fn=lambda c, v: setattr(c, "effect_speed", v),
        set_fn=lambda c, v: c.async_set_effect_speed(v),
    ),
    VCBleLightNumberDescription(
        key="music_sensitivity",
        translation_key="music_sensitivity",
        icon="mdi:microphone-settings",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.music_sensitivity,
        restore_fn=lambda c, v: setattr(c, "music_sensitivity", v),
        set_fn=lambda c, v: c.async_set_music_sensitivity(v),
    ),
    VCBleLightNumberDescription(
        key="ic_count",
        translation_key="ic_count",
        icon="mdi:led-strip-variant",
        entity_category=EntityCategory.CONFIG,
        native_min_value=IC_COUNT_MIN,
        native_max_value=IC_COUNT_MAX,
        native_step=1,
        mode=NumberMode.BOX,
        value_fn=lambda c: c.ic_count,
        restore_fn=lambda c, v: setattr(c, "ic_count", v),
        set_fn=lambda c, v: c.async_set_ic_count(v),
        supported_fn=lambda c: c.supports_ic_count,
    ),
    VCBleLightNumberDescription(
        key="white_level",
        translation_key="white_level",
        icon="mdi:white-balance-sunny",
        native_min_value=0,
        native_max_value=255,
        native_step=1,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.white_level,
        restore_fn=lambda c, v: setattr(c, "white_level", v),
        set_fn=lambda c, v: c.async_set_white_level(v),
        supported_fn=lambda c: c.supports_white,
    ),
    VCBleLightNumberDescription(
        key="cct_level",
        translation_key="cct_level",
        icon="mdi:thermometer",
        native_min_value=0,
        native_max_value=255,
        native_step=1,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.cct_level,
        restore_fn=lambda c, v: setattr(c, "cct_level", v),
        set_fn=lambda c, v: c.async_set_cct_level(v),
        supported_fn=lambda c: c.supports_cct,
    ),
    VCBleLightNumberDescription(
        key="motor_speed",
        translation_key="motor_speed",
        icon="mdi:rotate-right",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.motor_speed,
        restore_fn=lambda c, v: setattr(c, "motor_speed", v),
        set_fn=lambda c, v: c.async_set_motor(True, v),
        supported_fn=lambda c: c.supports_sphere,
    ),
    VCBleLightNumberDescription(
        key="laser_speed",
        translation_key="laser_speed",
        icon="mdi:star-four-points",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.SLIDER,
        value_fn=lambda c: c.laser_speed,
        restore_fn=lambda c, v: setattr(c, "laser_speed", v),
        set_fn=lambda c, v: c.async_set_laser(True, v),
        supported_fn=lambda c: c.supports_sphere,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up VC-BLELIGHT number entities."""
    client: VCBleLightClient = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VCBleLightNumberEntity(client, desc)
        for desc in NUMBER_DESCRIPTIONS
        if desc.supported_fn(client)
    ]
    async_add_entities(entities)


class VCBleLightNumberEntity(VCBleLightBaseEntity, NumberEntity, RestoreEntity):
    """Number control entity for VC-BLELIGHT."""

    entity_description: VCBleLightNumberDescription

    def __init__(
        self,
        client: VCBleLightClient,
        description: VCBleLightNumberDescription,
    ) -> None:
        super().__init__(client, description.key)
        self.entity_description = description

    async def async_added_to_hass(self) -> None:
        """Restore previous numeric value across Home Assistant restarts."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is None or last_state.state in ("unknown", "unavailable"):
            return
        try:
            restored = int(round(float(last_state.state)))
        except (TypeError, ValueError):
            return
        min_val = int(self.entity_description.native_min_value or 0)
        max_val = int(self.entity_description.native_max_value or restored)
        self.entity_description.restore_fn(
            self._client, max(min_val, min(max_val, restored))
        )

    @property
    def native_value(self) -> float:
        return float(self.entity_description.value_fn(self._client))

    async def async_set_native_value(self, value: float) -> None:
        await self.entity_description.set_fn(self._client, int(round(value)))
