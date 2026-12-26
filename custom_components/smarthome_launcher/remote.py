"""Remote platform replacing official androidtv_remote and forwarding desktop input."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from homeassistant.components.remote import RemoteEntity, RemoteEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEVICE_CLASS_WINDOWS_DESKTOP
from .entity import SmartHomeLauncherEntity

_WINDOWS_CAPS = frozenset({"remote_agent", "mcp", "windows_remote", "remote_v2"})
_INPUT_KINDS = frozenset({"click", "move", "drag", "scroll", "type", "shortcut", "key"})


def _has_windows_remote(coordinator: Any) -> bool:
    entry = getattr(coordinator, "config_entry", None)
    data = getattr(coordinator, "data", None)
    dclass = str(
        getattr(data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    caps = {str(c).lower() for c in (getattr(data, "capabilities", None) or ())}
    return dclass == DEVICE_CLASS_WINDOWS_DESKTOP or bool(caps & _WINDOWS_CAPS)


def _parse_input_command(raw: str) -> tuple[str, dict[str, Any]] | None:
    """Parse prefix commands like click:10,20, shortcut:CTRL+C, type:hi, key:ENTER."""
    if ":" not in raw:
        return None
    kind, arg = raw.split(":", 1)
    norm = kind.strip().lower()
    if norm not in _INPUT_KINDS:
        return None
    val = arg.strip()
    if norm in ("click", "move") and "," in val:
        parts = val.split(",", 1)
        try:
            return norm, {"x": int(parts[0]), "y": int(parts[1])}
        except ValueError:
            return norm, {}
    if norm == "scroll":
        try:
            return norm, {"deltaY": int(val)}
        except ValueError:
            return norm, {"deltaY": 0}
    if norm == "type":
        return norm, {"text": arg}
    if norm == "shortcut":
        return norm, {"keys": [k.strip() for k in val.split("+") if k.strip()]}
    if norm == "key":
        return norm, {"key": val}
    return norm, {}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Smart Home Launcher remote entity."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities([SmartHomeLauncherRemote(coord)])


class SmartHomeLauncherRemote(SmartHomeLauncherEntity, RemoteEntity):
    """Unified Android TV / Mobile / Desktop remote entity."""

    _attr_translation_key = "remote"
    _attr_supported_features = RemoteEntityFeature.ACTIVITY

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "remote")

    @property
    def is_on(self) -> bool:
        return bool(
            self.coordinator.data.online
            and self.coordinator.data.vitals.screen_on is not False
        )

    @property
    def current_activity(self) -> str | None:
        return self.coordinator.data.foreground_app

    async def async_turn_on(self, activity: str | None = None, **kwargs: Any) -> None:
        if activity:
            await self.coordinator.hub.async_launch_app(activity)
            return
        await self.coordinator.hub.async_send_key("WAKEUP")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.hub.async_send_key("SLEEP")

    async def async_send_command(self, command: Iterable[str], **kwargs: Any) -> None:
        companion = getattr(self.coordinator.hub, "companion", None)
        use_remote_input = companion is not None and _has_windows_remote(self.coordinator)
        for cmd in command:
            text = str(cmd)
            if use_remote_input:
                parsed = _parse_input_command(text)
                if parsed is not None:
                    kind, params = parsed
                    await companion.send_remote_input(kind, params)
                    continue
            await self.coordinator.hub.async_send_key(text)
