"""Text entity for the launcher Home Screen header banner."""

from __future__ import annotations

from typing import Any

from homeassistant.components.text import TextEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MAX_HOME_TEXT_LEN
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up home screen banner text entity."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities([HomeBannerTextEntity(coord)])


class HomeBannerTextEntity(SmartHomeLauncherEntity, TextEntity):
    """Single-line message displayed in the launcher header."""

    _attr_translation_key = "home_banner"
    _attr_native_max = MAX_HOME_TEXT_LEN

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "home_banner")

    @property
    def native_value(self) -> str:
        return self.coordinator.data.home_banner_text

    async def async_set_value(self, value: str) -> None:
        clean = value.strip()[:MAX_HOME_TEXT_LEN]
        self.coordinator.data.home_banner_text = clean
        self.coordinator.async_set_updated_data(self.coordinator.data)
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "home_text",
            {"text": clean},
        )
