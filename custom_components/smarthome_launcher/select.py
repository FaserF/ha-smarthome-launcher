"""Select entities: Profile, Theme, Screensaver Scenario, Ambilight Mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import AMBILIGHT_MODES, SCREENSAVER_SCENARIOS
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up select entities."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import build_media_hub_selects

        async_add_entities(
            build_media_hub_selects(runtime.media_hub_coordinator, entry)
        )
        return
    if runtime.coordinator is None:
        return
    coord = runtime.coordinator
    entities: list[SelectEntity] = [
        ProfileSelectEntity(coord),
        ThemeSelectEntity(coord),
        ScreensaverScenarioSelectEntity(coord),
        AmbilightModeSelectEntity(coord),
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
        entities.append(TclAudioOutputSelectEntity(coord))
    async_add_entities(entities)


class ProfileSelectEntity(SmartHomeLauncherEntity, SelectEntity):
    """Active launcher user profile selector."""

    _attr_translation_key = "profile"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "profile")

    @property
    def options(self) -> list[str]:
        return [p.name for p in self.coordinator.data.profiles] or ["Default"]

    @property
    def current_option(self) -> str | None:
        active_id = self.coordinator.data.active_profile_id
        for p in self.coordinator.data.profiles:
            if p.profile_id == active_id:
                return p.name
        return self.options[0] if self.options else None

    async def async_select_option(self, option: str) -> None:
        target_id = next(
            (p.profile_id for p in self.coordinator.data.profiles if p.name == option),
            option,
        )
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "select_profile",
            {"id": target_id},
        )


class ThemeSelectEntity(SmartHomeLauncherEntity, SelectEntity):
    """Active launcher theme selector."""

    _attr_translation_key = "theme"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "theme")

    @property
    def options(self) -> list[str]:
        return list(self.coordinator.data.themes) or ["default"]

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.active_theme or self.options[0]

    async def async_select_option(self, option: str) -> None:
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "set_theme",
            {"theme": option},
        )


class ScreensaverScenarioSelectEntity(SmartHomeLauncherEntity, SelectEntity):
    """Ambient screensaver scenario selector."""

    _attr_translation_key = "screensaver_scenario"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "screensaver_scenario")

    @property
    def options(self) -> list[str]:
        return list(SCREENSAVER_SCENARIOS)

    @property
    def current_option(self) -> str:
        return self.coordinator.data.screensaver_scenario

    async def async_select_option(self, option: str) -> None:
        self.coordinator.data.screensaver_scenario = option
        self.coordinator.async_set_updated_data(self.coordinator.data)


class TclAudioOutputSelectEntity(SmartHomeLauncherEntity, SelectEntity):
    """Native TCL audio output selector (Settings.Global tcl_device_out_type)."""

    _attr_translation_key = "audio_output"
    _attr_icon = "mdi:audio-video"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "audio_output")

    @property
    def options(self) -> list[str]:
        opts = getattr(self.coordinator.data, "audio_output_options", None)
        return list(opts) if opts else ["auto", "speaker", "bluetooth", "speaker_and_bluetooth", "headphone", "speaker_and_headphone", "hdmi_arc", "spdif"]

    @property
    def current_option(self) -> str | None:
        return getattr(self.coordinator.data, "audio_output", None) or "auto"

    async def async_select_option(self, option: str) -> None:
        if self.coordinator.hub.companion is not None:
            res = await self.coordinator.hub.companion.async_set_tcl_audio_output(option)
            if isinstance(res, dict) and res.get("audio_output"):
                self.coordinator.data.audio_output = str(res["audio_output"])
            else:
                self.coordinator.data.audio_output = option
        else:
            self.coordinator.data.audio_output = option
        self.coordinator.async_set_updated_data(self.coordinator.data)


class AmbilightModeSelectEntity(SmartHomeLauncherEntity, SelectEntity):
    """Ambilight / wallpaper sync mode selector."""

    _attr_translation_key = "ambilight_mode"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "ambilight_mode")

    @property
    def options(self) -> list[str]:
        return list(AMBILIGHT_MODES)

    @property
    def current_option(self) -> str:
        return self.coordinator.data.ambilight_mode

    async def async_select_option(self, option: str) -> None:
        self.coordinator.data.ambilight_mode = option
        self.coordinator.data.ambilight_enabled = option != "off"
        if option == "off":
            await self.coordinator.config_entry.runtime_data.ambilight.async_restore_lights()
        self.coordinator.async_set_updated_data(self.coordinator.data)
