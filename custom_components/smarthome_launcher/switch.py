"""Switch entities for Ambilight, Screensaver, and Private DNS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SmartHomeLauncherEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switch entities."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import MediaHubMuteSwitch

        async_add_entities([MediaHubMuteSwitch(runtime.media_hub_coordinator, entry)])
        return
    if runtime.coordinator is None:
        return
    coord = runtime.coordinator
    async_add_entities(
        [
            AmbilightSwitchEntity(coord),
            ScreensaverSwitchEntity(coord),
            PrivateDnsSwitchEntity(coord),
        ]
    )


class AmbilightSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Toggle Ambilight / wallpaper sync."""

    _attr_translation_key = "ambilight"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "ambilight")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.ambilight_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.data.ambilight_enabled = True
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.data.ambilight_enabled = False
        await (
            self.coordinator.config_entry.runtime_data.ambilight.async_restore_lights()
        )
        self.coordinator.async_set_updated_data(self.coordinator.data)


class ScreensaverSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Toggle ambient screensaver state."""

    _attr_translation_key = "screensaver"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "screensaver")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.screensaver_active

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.data.screensaver_active = True
        await self.coordinator.hub.async_send_key("SCREENSAVER")
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.data.screensaver_active = False
        await self.coordinator.hub.async_send_key("WAKEUP")
        self.coordinator.async_set_updated_data(self.coordinator.data)


class PrivateDnsSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Toggle Private DNS via Companion tweaks."""

    _attr_translation_key = "private_dns"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "private_dns")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.private_dns_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        hostname = str(
            self.coordinator.config_entry.options.get(
                "private_dns_hostname", "dns.adguard-dns.com"
            )
            or "dns.adguard-dns.com"
        )
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.async_set_tweak(
                "private_dns", hostname
            )
        self.coordinator.data.private_dns_enabled = True
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.async_set_tweak("private_dns", "off")
        self.coordinator.data.private_dns_enabled = False
        self.coordinator.async_set_updated_data(self.coordinator.data)
