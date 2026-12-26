"""On-demand screenshot Camera entities (Android + Windows Desktop Companion v2)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ALLOW_PRIVILEGED_ACTIONS, DEVICE_CLASS_WINDOWS_DESKTOP
from .entity import SmartHomeLauncherEntity
from .exceptions import (
    CannotConnect,
    CommandTimeout,
    InvalidAuth,
    PrivilegedActionDisabled,
)

_LOGGER = logging.getLogger(__name__)
_WINDOWS_CAPS = frozenset({"remote_agent", "mcp", "windows_remote", "remote_v2"})


def _has_windows_remote(coordinator: Any) -> bool:
    entry = getattr(coordinator, "config_entry", None)
    data = getattr(coordinator, "data", None)
    dclass = str(
        getattr(data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    caps = {str(c).lower() for c in (getattr(data, "capabilities", None) or ())}
    return dclass == DEVICE_CLASS_WINDOWS_DESKTOP or bool(caps & _WINDOWS_CAPS)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up screenshot camera entities."""
    coord = entry.runtime_data.coordinator
    if coord is None:
        return
    entities: list[Camera] = [SmartHomeLauncherScreenCamera(coord)]
    if _has_windows_remote(coord):
        entities.append(WindowsDesktopScreenCamera(coord))
    async_add_entities(entities)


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


class WindowsDesktopScreenCamera(SmartHomeLauncherEntity, Camera):
    """On-demand Windows Desktop Companion v2 screenshot camera."""

    _attr_translation_key = "windows_screen"
    content_type = "image/png"

    def __init__(self, coordinator: Any) -> None:
        SmartHomeLauncherEntity.__init__(self, coordinator, "windows_screen_camera")
        Camera.__init__(self)

    @property
    def available(self) -> bool:
        companion = getattr(self.coordinator.hub, "companion", None)
        return super().available and companion is not None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        companion = getattr(self.coordinator.hub, "companion", None)
        if companion is None:
            return None
        try:
            return await companion.fetch_remote_screenshot()
        except (CannotConnect, CommandTimeout, InvalidAuth, PrivilegedActionDisabled) as err:
            _LOGGER.debug("Windows desktop screenshot unavailable: %s", err)
            return None
