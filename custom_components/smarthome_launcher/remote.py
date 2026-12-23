"""Remote platform replacing official androidtv_remote."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from homeassistant.components.remote import RemoteEntity, RemoteEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SmartHomeLauncherEntity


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
        for cmd in command:
            await self.coordinator.hub.async_send_key(str(cmd))
