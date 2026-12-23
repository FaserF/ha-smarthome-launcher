"""On-demand screenshot Camera entity (gated by allow_privileged_actions)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ALLOW_PRIVILEGED_ACTIONS
from .entity import SmartHomeLauncherEntity
from .exceptions import PrivilegedActionDisabled


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up screenshot camera entity (disabled by default for privacy)."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities([SmartHomeLauncherScreenCamera(coord)])


class SmartHomeLauncherScreenCamera(SmartHomeLauncherEntity, Camera):
    """On-demand throttled screenshot camera."""

    _attr_translation_key = "screen"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: Any) -> None:
        SmartHomeLauncherEntity.__init__(self, coordinator, "screen_camera")
        Camera.__init__(self)

    @property
    def _privileged_enabled(self) -> bool:
        return bool(
            self.coordinator.config_entry.options.get(
                CONF_ALLOW_PRIVILEGED_ACTIONS, False
            )
        )

    @property
    def available(self) -> bool:
        return super().available and self._privileged_enabled

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        if not self._privileged_enabled:
            raise PrivilegedActionDisabled(
                "Screenshots require 'Allow privileged ADB/device management' in options"
            )
        return await self.coordinator.hub.async_screenshot()
