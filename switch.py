"""Switch platform for VC-BLELIGHT auto-off timer and sphere projector controls."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
from .device import VCBleLightClient
from .entity import VCBleLightBaseEntity


@dataclass(frozen=True, kw_only=True)
class VCBleLightSwitchDescription(SwitchEntityDescription):
    """Describes a VC-BLELIGHT switch entity."""

    is_on_fn: Callable[[VCBleLightClient], bool]
    restore_fn: Callable[[VCBleLightClient, bool], None]
    set_fn: Callable[[VCBleLightClient, bool], Awaitable[None]]
    supported_fn: Callable[[VCBleLightClient], bool] = lambda _client: True


SWITCH_DESCRIPTIONS: tuple[VCBleLightSwitchDescription, ...] = (
    VCBleLightSwitchDescription(
        key="motor_switch",
        translation_key="motor_switch",
        icon="mdi:rotate-right",
        is_on_fn=lambda c: c.motor_on,
        restore_fn=lambda c, v: setattr(c, "motor_on", v),
        set_fn=lambda c, v: c.async_set_motor(v),
        supported_fn=lambda c: c.supports_sphere,
    ),
    VCBleLightSwitchDescription(
        key="laser_switch",
        translation_key="laser_switch",
        icon="mdi:star-four-points",
        is_on_fn=lambda c: c.laser_on,
        restore_fn=lambda c, v: setattr(c, "laser_on", v),
        set_fn=lambda c, v: c.async_set_laser(v),
        supported_fn=lambda c: c.supports_sphere,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up VC-BLELIGHT switch entities."""
    client: VCBleLightClient = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VCBleLightSwitchEntity(client, desc)
        for desc in SWITCH_DESCRIPTIONS
        if desc.supported_fn(client)
    ]
    async_add_entities(entities)


class VCBleLightSwitchEntity(VCBleLightBaseEntity, SwitchEntity, RestoreEntity):
    """Switch control entity for VC-BLELIGHT."""

    entity_description: VCBleLightSwitchDescription

    def __init__(
        self,
        client: VCBleLightClient,
        description: VCBleLightSwitchDescription,
    ) -> None:
        super().__init__(client, description.key)
        self.entity_description = description

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is None or last_state.state in ("unknown", "unavailable"):
            return
        self.entity_description.restore_fn(self._client, last_state.state == "on")

    @property
    def is_on(self) -> bool:
        return self.entity_description.is_on_fn(self._client)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.entity_description.set_fn(self._client, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.entity_description.set_fn(self._client, False)
