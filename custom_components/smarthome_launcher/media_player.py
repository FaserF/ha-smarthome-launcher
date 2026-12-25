"""Media Player platform replacing official Android TV media_player."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SmartHomeLauncherEntity

_SUPPORTED_FEATURES = (
    MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.SELECT_SOURCE
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Smart Home Launcher or Media Hub media player."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import MediaHubPlayerEntity

        async_add_entities([MediaHubPlayerEntity(runtime.media_hub_coordinator, entry)])
        return
    if runtime.coordinator is not None:
        async_add_entities([SmartHomeLauncherMediaPlayer(runtime.coordinator)])


class SmartHomeLauncherMediaPlayer(SmartHomeLauncherEntity, MediaPlayerEntity):
    """Unified Android TV / Mobile / Desktop media player."""

    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_supported_features = _SUPPORTED_FEATURES

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "media_player")

    @property
    def state(self) -> MediaPlayerState:
        data = self.coordinator.data
        if not data.online:
            return MediaPlayerState.OFF
        if data.vitals.screen_on is False:
            return MediaPlayerState.STANDBY
        m_state = (data.media.state or "").lower()
        if m_state == "playing":
            return MediaPlayerState.PLAYING
        if m_state == "paused":
            return MediaPlayerState.PAUSED
        if m_state == "buffering":
            return MediaPlayerState.BUFFERING
        return MediaPlayerState.IDLE

    @property
    def app_id(self) -> str | None:
        return (
            self.coordinator.data.media.app_id or self.coordinator.data.foreground_app
        )

    @property
    def app_name(self) -> str | None:
        data = self.coordinator.data
        return (
            data.media.app_name
            or data.foreground_app_name
            or data.installed_apps.get(data.foreground_app or "")
        )

    @property
    def media_title(self) -> str | None:
        return self.coordinator.data.media.title

    @property
    def media_artist(self) -> str | None:
        return self.coordinator.data.media.artist

    @property
    def media_album_name(self) -> str | None:
        return self.coordinator.data.media.album

    @property
    def media_series_title(self) -> str | None:
        return self.coordinator.data.media.series_title

    @property
    def media_duration(self) -> int | None:
        return self.coordinator.data.media.duration

    @property
    def media_position(self) -> int | None:
        return self.coordinator.data.media.position

    @property
    def media_position_updated_at(self) -> datetime | None:
        return self.coordinator.data.media.position_updated_at

    @property
    def media_image_url(self) -> str | None:
        return self.coordinator.data.media.artwork_url

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {}
        media = self.coordinator.data.media
        if media.paused_at is not None:
            attrs["paused_at"] = media.paused_at.isoformat()
        if media.series_title:
            attrs["series_title"] = media.series_title
        return attrs

    @property
    def volume_level(self) -> float | None:
        return self.coordinator.data.media.volume_level

    @property
    def is_volume_muted(self) -> bool | None:
        return self.coordinator.data.media.is_volume_muted

    @property
    def source(self) -> str | None:
        return self.app_name

    @property
    def source_list(self) -> list[str]:
        return sorted(set(self.coordinator.data.installed_apps.values()))

    async def async_turn_on(self) -> None:
        await self.coordinator.hub.async_send_key("WAKEUP")

    async def async_turn_off(self) -> None:
        await self.coordinator.hub.async_send_key("SLEEP")

    async def async_media_play(self) -> None:
        await self.coordinator.hub.async_send_key("MEDIA_PLAY")

    async def async_media_pause(self) -> None:
        await self.coordinator.hub.async_send_key("MEDIA_PAUSE")

    async def async_media_stop(self) -> None:
        await self.coordinator.hub.async_send_key("MEDIA_STOP")

    async def async_media_next_track(self) -> None:
        await self.coordinator.hub.async_send_key("MEDIA_NEXT")

    async def async_media_previous_track(self) -> None:
        await self.coordinator.hub.async_send_key("MEDIA_PREVIOUS")

    async def async_volume_up(self) -> None:
        await self.coordinator.hub.async_send_key("VOLUME_UP")

    async def async_volume_down(self) -> None:
        await self.coordinator.hub.async_send_key("VOLUME_DOWN")

    async def async_mute_volume(self, mute: bool) -> None:
        await self.coordinator.hub.async_send_key("MUTE")

    async def async_select_source(self, source: str) -> None:
        apps = self.coordinator.data.installed_apps
        pkg = next(
            (p for p, label in apps.items() if label == source or p == source),
            source,
        )
        await self.coordinator.hub.async_launch_app(pkg)
