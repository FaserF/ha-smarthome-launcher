"""Action Button entities for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import SmartHomeLauncherCoordinator
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command


@dataclass(frozen=True, kw_only=True)
class LauncherButtonDescription(ButtonEntityDescription):
    """Describes a Smart Home Launcher button."""

    press_fn: Callable[[SmartHomeLauncherCoordinator], Awaitable[Any]]


BUTTON_DESCRIPTIONS: tuple[LauncherButtonDescription, ...] = (
    LauncherButtonDescription(
        key="check_updates",
        translation_key="check_updates",
        entity_category=EntityCategory.DIAGNOSTIC,
        press_fn=lambda c: (
            c.hub.companion.async_check_updates()
            if c.hub.companion
            else c.async_request_refresh()
        ),
    ),
    LauncherButtonDescription(
        key="start_screensaver",
        translation_key="start_screensaver",
        press_fn=lambda c: c.hub.async_send_key("SCREENSAVER"),
    ),
    LauncherButtonDescription(
        key="next_wallpaper",
        translation_key="next_wallpaper",
        press_fn=lambda c: _ws_noop(c, "next_wallpaper"),
    ),
    LauncherButtonDescription(
        key="clear_caches",
        translation_key="clear_caches",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: (
            c.hub.companion.async_set_tweak("clear_caches", True)
            if c.hub.companion
            else _noop()
        ),
    ),
    LauncherButtonDescription(
        key="sync_backup",
        translation_key="sync_backup",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: (
            c.hub.companion.async_export_backup() if c.hub.companion else _noop()
        ),
    ),
    LauncherButtonDescription(
        key="restore_backup",
        translation_key="restore_backup",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: (
            c.hub.companion.async_restore_backup({}) if c.hub.companion else _noop()
        ),
    ),
    LauncherButtonDescription(
        key="wake",
        translation_key="wake",
        press_fn=lambda c: c.hub.async_send_key("WAKEUP"),
    ),
    LauncherButtonDescription(
        key="sleep",
        translation_key="sleep",
        press_fn=lambda c: c.hub.async_send_key("SLEEP"),
    ),
    LauncherButtonDescription(
        key="reboot",
        translation_key="reboot",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.hub.async_shell("reboot"),
    ),
)


async def _noop() -> None:
    return None


async def _ws_noop(coord: SmartHomeLauncherCoordinator, command: str) -> None:
    async_send_device_command(coord.hass, coord.data.device_id, command, {})


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up button entities."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities(
            [LauncherButtonEntity(coord, desc) for desc in BUTTON_DESCRIPTIONS]
        )


class LauncherButtonEntity(SmartHomeLauncherEntity, ButtonEntity):
    """Action button entity."""

    entity_description: LauncherButtonDescription

    def __init__(
        self,
        coordinator: SmartHomeLauncherCoordinator,
        description: LauncherButtonDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await self.entity_description.press_fn(self.coordinator)
