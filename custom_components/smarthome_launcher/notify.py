"""Rich floating overlay Notify entity for Smart Home Launcher."""

from __future__ import annotations

import uuid
from typing import Any

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DATA_PENDING_NOTIFICATIONS,
    MAX_NOTIFICATION_MSG_LEN,
    MAX_NOTIFICATION_TITLE_LEN,
)
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Smart Home Launcher notify entity."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities([SmartHomeLauncherNotifyEntity(coord)])


class SmartHomeLauncherNotifyEntity(SmartHomeLauncherEntity, NotifyEntity):
    """Sends rich overlay notifications over smarthome_launcher/* WS."""

    _attr_translation_key = "notify"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "notify")

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        notice_id = uuid.uuid4().hex[:16]
        pending = self.hass.data.setdefault(DATA_PENDING_NOTIFICATIONS, {})
        pending[notice_id] = set()
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "notify",
            {
                "id": notice_id,
                "title": (title or "")[:MAX_NOTIFICATION_TITLE_LEN],
                "message": message[:MAX_NOTIFICATION_MSG_LEN],
            },
        )
