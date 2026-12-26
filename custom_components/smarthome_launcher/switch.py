"""Switch entities for Ambilight, Screensaver, Private DNS, and Windows Remote."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEVICE_CLASS_WINDOWS_DESKTOP
from .entity import SmartHomeLauncherEntity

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
    """Set up switch entities."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import MediaHubMuteSwitch

        async_add_entities([MediaHubMuteSwitch(runtime.media_hub_coordinator, entry)])
        return
    if runtime.coordinator is None:
        return
    coord = runtime.coordinator
    entities: list[SwitchEntity] = [
        AmbilightSwitchEntity(coord),
        ScreensaverSwitchEntity(coord),
        PrivateDnsSwitchEntity(coord),
    ]
    dclass = str(
        getattr(coord.data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    if (
        bool(getattr(coord.data, "tcl_tv_supported", False))
        or "tcl_tv" in (getattr(coord.data, "capabilities", None) or ())
        or dclass == "android_tv"
    ):
        entities.append(TclAudioOnlySwitchEntity(coord))
    if _has_windows_remote(coord):
        entities.extend(
            [
                RemoteAgentSwitchEntity(coord),
                RemoteKillSwitchEntity(coord),
                WindowsMasterMuteSwitchEntity(coord),
            ]
        )
    async_add_entities(entities)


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
        await self.coordinator.config_entry.runtime_data.ambilight.async_restore_lights()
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
            await self.coordinator.hub.companion.async_set_tweak("private_dns", hostname)
        self.coordinator.data.private_dns_enabled = True
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.async_set_tweak("private_dns", "off")
        self.coordinator.data.private_dns_enabled = False
        self.coordinator.async_set_updated_data(self.coordinator.data)


class TclAudioOnlySwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Toggle native TCL Audio Only mode (screen off, audio continues)."""

    _attr_translation_key = "audio_only"
    _attr_icon = "mdi:television-off"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "audio_only")

    @property
    def is_on(self) -> bool:
        return bool(getattr(self.coordinator.data, "audio_only", False))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"audio_only_mode": getattr(self.coordinator.data, "audio_only_mode", "none")}

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            res = await self.coordinator.hub.companion.async_set_tcl_audio_only(True)
            if isinstance(res, dict):
                self.coordinator.data.audio_only = bool(res.get("audio_only", True))
                self.coordinator.data.audio_only_mode = str(res.get("audio_only_mode", "blackout_overlay"))
        else:
            self.coordinator.data.audio_only = True
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            res = await self.coordinator.hub.companion.async_set_tcl_audio_only(False)
            if isinstance(res, dict):
                self.coordinator.data.audio_only = bool(res.get("audio_only", False))
                self.coordinator.data.audio_only_mode = str(res.get("audio_only_mode", "none"))
        else:
            self.coordinator.data.audio_only = False
        self.coordinator.async_set_updated_data(self.coordinator.data)


class RemoteAgentSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Master enable switch for Desktop Remote Agent v2 policy."""

    _attr_translation_key = "remote_agent_enabled"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "remote_agent_enabled")
        self._enabled = True

    @property
    def is_on(self) -> bool:
        return self._enabled and not bool(
            getattr(self.coordinator.data, "remote_kill_switch", False)
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.update_policy({"enabled": True})
        self._enabled = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.update_policy({"enabled": False})
        self._enabled = False
        self.async_write_ha_state()


class RemoteKillSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Emergency kill switch disabling all remote-control actions when ON."""

    _attr_translation_key = "remote_kill_switch"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "remote_kill_switch")
        self._engaged = False

    @property
    def is_on(self) -> bool:
        return self._engaged or bool(
            getattr(self.coordinator.data, "remote_kill_switch", False)
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.update_policy({"enabled": False})
        self._engaged = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.update_policy({"enabled": True})
        self._engaged = False
        self.async_write_ha_state()


class WindowsMasterMuteSwitchEntity(SmartHomeLauncherEntity, SwitchEntity):
    """Master audio mute switch for Windows Desktop Companion."""

    _attr_translation_key = "windows_master_mute"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "windows_master_mute")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.media.is_volume_muted)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.system_action("mute", {"value": True})
        self.coordinator.data.media.is_volume_muted = True
        self.coordinator.async_set_updated_data(self.coordinator.data)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.hub.companion is not None:
            await self.coordinator.hub.companion.system_action("mute", {"value": False})
        self.coordinator.data.media.is_volume_muted = False
        self.coordinator.async_set_updated_data(self.coordinator.data)
