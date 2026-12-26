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

from .const import DEVICE_CLASS_WINDOWS_DESKTOP
from .coordinator import SmartHomeLauncherCoordinator
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command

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


@dataclass(frozen=True, kw_only=True)
class LauncherButtonDescription(ButtonEntityDescription):
    """Describes a Smart Home Launcher button."""

    press_fn: Callable[[SmartHomeLauncherCoordinator], Awaitable[Any]]


async def _noop() -> None:
    return None


async def _ws_noop(coord: SmartHomeLauncherCoordinator, command: str) -> None:
    async_send_device_command(coord.hass, coord.data.device_id, command, {})


async def _win_sys_action(coord: SmartHomeLauncherCoordinator, action: str) -> None:
    if coord.hub.companion is not None:
        await coord.hub.companion.system_action(action)


async def _win_refresh_screenshot(coord: SmartHomeLauncherCoordinator) -> None:
    if coord.hub.companion is not None:
        await coord.hub.companion.fetch_remote_screenshot()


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

TCL_BUTTON_DESCRIPTIONS: tuple[LauncherButtonDescription, ...] = (
    LauncherButtonDescription(
        key="tcl_tv_settings",
        translation_key="tcl_tv_settings",
        icon="mdi:tune",
        press_fn=lambda c: (
            c.hub.companion.async_open_tcl_settings("main")
            if c.hub.companion
            else _noop()
        ),
    ),
    LauncherButtonDescription(
        key="tcl_audio_only_toggle",
        translation_key="tcl_audio_only_toggle",
        icon="mdi:television-off",
        press_fn=lambda c: (
            c.hub.companion.async_set_tcl_audio_only(None)
            if c.hub.companion
            else _noop()
        ),
    ),
)

WINDOWS_BUTTON_DESCRIPTIONS: tuple[LauncherButtonDescription, ...] = (
    LauncherButtonDescription(
        key="lock_pc",
        translation_key="lock_pc",
        press_fn=lambda c: _win_sys_action(c, "lock"),
    ),
    LauncherButtonDescription(
        key="display_off",
        translation_key="display_off",
        press_fn=lambda c: _win_sys_action(c, "display_off"),
    ),
    LauncherButtonDescription(
        key="sleep_pc",
        translation_key="sleep_pc",
        press_fn=lambda c: _win_sys_action(c, "sleep"),
    ),
    LauncherButtonDescription(
        key="refresh_screenshot",
        translation_key="refresh_screenshot",
        press_fn=_win_refresh_screenshot,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up button entities."""
    coord = entry.runtime_data.coordinator
    if coord is None:
        return
    descs = list(BUTTON_DESCRIPTIONS)
    dclass = str(
        getattr(coord.data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    if (
        bool(getattr(coord.data, "tcl_tv_supported", False))
        or "tcl_tv" in (getattr(coord.data, "capabilities", None) or ())
        or dclass == "android_tv"
    ):
        descs.extend(TCL_BUTTON_DESCRIPTIONS)
    if _has_windows_remote(coord):
        descs.extend(WINDOWS_BUTTON_DESCRIPTIONS)
    async_add_entities([LauncherButtonEntity(coord, desc) for desc in descs])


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
