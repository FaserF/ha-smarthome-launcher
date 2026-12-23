"""Media Hub entity classes migrated with 100% parity from ha-revera."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    AUTOMIX_MODES,
    CONF_AUDIO_FORMAT,
    DEFAULT_AUDIO_FORMAT,
    DOMAIN,
    DSP_PRESETS,
    SETUP_MODE_MEDIA_HUB_COMPANION,
)
from .media_hub_coordinator import MediaHubCoordinator

SUPPORT_MEDIA_HUB = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.SEEK
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.SHUFFLE_SET
    | MediaPlayerEntityFeature.REPEAT_SET
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA
    | MediaPlayerEntityFeature.GROUPING
)


def _mh_device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="FaserF",
        model="Media Hub",
    )


class MediaHubPlayerEntity(CoordinatorEntity[MediaHubCoordinator], MediaPlayerEntity):
    """Media player entity exposing Media Hub or Companion playback."""

    _attr_has_entity_name = True
    _attr_name = "Player"
    _attr_supported_features = SUPPORT_MEDIA_HUB
    _attr_media_content_type = MediaType.MUSIC

    def __init__(self, coordinator: MediaHubCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_player"
        self._attr_device_info = _mh_device_info(entry)

    def _pb(self) -> dict[str, Any]:
        return dict((self.coordinator.data or {}).get("playback") or {})

    @property
    def state(self) -> MediaPlayerState:
        raw = str(self._pb().get("state") or "idle").lower()
        if raw == "playing":
            return MediaPlayerState.PLAYING
        if raw == "paused":
            return MediaPlayerState.PAUSED
        if raw in ("idle", "standby"):
            return MediaPlayerState.IDLE
        return MediaPlayerState.OFF

    @property
    def media_title(self) -> str | None:
        trk = self._pb().get("track") or {}
        return trk.get("name") or trk.get("title")

    @property
    def media_artist(self) -> str | None:
        trk = self._pb().get("track") or {}
        artists = trk.get("artists") or []
        if isinstance(artists, list) and artists:
            return ", ".join(str(a.get("name") or "") for a in artists if a.get("name"))
        return trk.get("artist")

    @property
    def media_album_name(self) -> str | None:
        trk = self._pb().get("track") or {}
        alb = trk.get("album")
        return alb.get("name") if isinstance(alb, dict) else alb

    @property
    def media_image_url(self) -> str | None:
        trk = self._pb().get("track") or {}
        return trk.get("image")

    @property
    def media_duration(self) -> int | None:
        ms = self._pb().get("duration_ms")
        return int(ms / 1000) if isinstance(ms, (int, float)) and ms > 0 else None

    @property
    def media_position(self) -> int | None:
        ms = self._pb().get("position_ms")
        return int(ms / 1000) if isinstance(ms, (int, float)) else None

    @property
    def volume_level(self) -> float | None:
        vol = self._pb().get("volume")
        return float(vol) if isinstance(vol, (int, float)) else None

    @property
    def is_volume_muted(self) -> bool | None:
        return bool(self._pb().get("is_muted", False))

    @property
    def shuffle(self) -> bool | None:
        return bool(self._pb().get("shuffle", False))

    @property
    def repeat(self) -> RepeatMode | None:
        rep = str(self._pb().get("repeat") or "off").lower()
        if rep == "one":
            return RepeatMode.ONE
        if rep == "all":
            return RepeatMode.ALL
        return RepeatMode.OFF

    @property
    def source_list(self) -> list[str]:
        devices = list(self._pb().get("devices") or [])
        casts = list((self.coordinator.data or {}).get("cast_devices") or [])
        names = [str(d.get("name")) for d in devices if d.get("name")]
        names.extend(f"Cast: {c.get('name')}" for c in casts if c.get("name"))
        return names

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data: dict[str, Any] = self.coordinator.data or {}
        return {
            key: data[key]
            for key in ("palette_hex", "rgb_color", "automix_mode", "signal_path")
            if data.get(key)
        }

    async def _send(self, action: str, **kwargs: Any) -> None:
        if (
            self.coordinator.mode == SETUP_MODE_MEDIA_HUB_COMPANION
            or self.coordinator.client is None
        ):
            self.coordinator.queue_companion_command(action, **kwargs)
            return
        await self.coordinator.client.send_command(action, **kwargs)
        await self.coordinator.async_request_refresh()

    async def async_media_play(self) -> None:
        await self._send("play")

    async def async_media_pause(self) -> None:
        await self._send("pause")

    async def async_media_stop(self) -> None:
        await self._send("pause")

    async def async_media_next_track(self) -> None:
        await self._send("next")

    async def async_media_previous_track(self) -> None:
        await self._send("previous")

    async def async_media_seek(self, position: float) -> None:
        await self._send("seek", position_ms=int(position * 1000))

    async def async_set_volume_level(self, volume: float) -> None:
        await self._send("volume", volume=volume)

    async def async_mute_volume(self, mute: bool) -> None:
        await self._send("mute" if mute else "unmute")

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self._send("shuffle", shuffle=shuffle)

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        rep = (
            "one"
            if repeat == RepeatMode.ONE
            else ("all" if repeat == RepeatMode.ALL else "off")
        )
        await self._send("repeat", repeat=rep)

    async def async_select_source(self, source: str) -> None:
        if source.startswith("Cast: ") and self.coordinator.client is not None:
            target = source.removeprefix("Cast: ")
            casts = list((self.coordinator.data or {}).get("cast_devices") or [])
            match = next((c for c in casts if c.get("name") == target), None)
            if match:
                fmt = str(
                    self._entry.options.get(CONF_AUDIO_FORMAT, DEFAULT_AUDIO_FORMAT)
                )
                await self.coordinator.client.cast_play(
                    str(match["id"]), f"Media Hub ({fmt})"
                )
            return
        devices = list(self._pb().get("devices") or [])
        match = next((d for d in devices if d.get("name") == source), None)
        if match:
            await self._send("transfer", device_id=match["id"])

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        await self._send("play", uri=media_id)


@dataclass(frozen=True, kw_only=True)
class MediaHubSensorDescription(SensorEntityDescription):
    """Describes a Media Hub sensor."""

    value_fn: Callable[[dict[str, Any]], Any]


MEDIA_HUB_SENSORS: tuple[MediaHubSensorDescription, ...] = (
    MediaHubSensorDescription(
        key="connection_state",
        name="Connection State",
        icon="mdi:lan-connect",
        value_fn=lambda d: "connected" if d.get("status") else "disconnected",
    ),
    MediaHubSensorDescription(
        key="loaded_extensions",
        name="Loaded Extensions",
        icon="mdi:puzzle",
        value_fn=lambda d: len((d.get("extensions") or {}).get("extensions") or []),
    ),
    MediaHubSensorDescription(
        key="spotify_cdp_capability",
        name="Private CDP Bridge",
        icon="mdi:shield-key",
        value_fn=lambda d: ((d.get("status") or {}).get("capabilities") or {}).get(
            "spotify_cdp", "unavailable"
        ),
    ),
)


class MediaHubSensorEntity(CoordinatorEntity[MediaHubCoordinator], SensorEntity):
    """Diagnostic status sensor for Media Hub."""

    entity_description: MediaHubSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MediaHubCoordinator,
        entry: ConfigEntry,
        description: MediaHubSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = _mh_device_info(entry)

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})


class MediaHubAdMuteBinarySensor(
    CoordinatorEntity[MediaHubCoordinator], BinarySensorEntity
):
    """Indicates whether server-side ad muting is currently active."""

    _attr_has_entity_name = True
    _attr_name = "Ad Mute Active"
    _attr_icon = "mdi:volume-off"

    def __init__(self, coordinator: MediaHubCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_ad_mute_active"
        self._attr_device_info = _mh_device_info(entry)

    @property
    def is_on(self) -> bool:
        pb = (self.coordinator.data or {}).get("playback") or {}
        return bool(pb.get("ad_muted", False))


class MediaHubMuteSwitch(CoordinatorEntity[MediaHubCoordinator], SwitchEntity):
    """Manual mute switch for the Media Hub virtual audio sink."""

    _attr_has_entity_name = True
    _attr_name = "Sink Mute"
    _attr_icon = "mdi:volume-mute"

    def __init__(self, coordinator: MediaHubCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_sink_mute"
        self._attr_device_info = _mh_device_info(entry)

    @property
    def is_on(self) -> bool:
        pb = (self.coordinator.data or {}).get("playback") or {}
        return bool(pb.get("is_muted", False))

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self.coordinator.client:
            await self.coordinator.client.send_command("mute")
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.client:
            await self.coordinator.client.send_command("unmute")
            await self.coordinator.async_request_refresh()


class MediaHubSelectEntity(CoordinatorEntity[MediaHubCoordinator], SelectEntity):
    """Select entity for Automix Mode or Audio Lab DSP preset."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MediaHubCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        options: list[str],
        default: str,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._default = default
        self._attr_name = name
        self._attr_options = options
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = _mh_device_info(entry)

    @property
    def current_option(self) -> str:
        data: dict[str, Any] = self.coordinator.data or {}
        val = str(data.get(self._key) or self._default)
        return val if val in self._attr_options else self._default

    async def async_select_option(self, option: str) -> None:
        if self.coordinator.data is None:
            self.coordinator.data = {}
        self.coordinator.data[self._key] = option
        if self.hass is not None:
            self.async_write_ha_state()


class MediaHubCrossfadeNumber(CoordinatorEntity[MediaHubCoordinator], NumberEntity):
    """Configures Dual-Deck crossfade duration in seconds."""

    _attr_has_entity_name = True
    _attr_name = "Crossfade Duration"
    _attr_native_min_value = 0.0
    _attr_native_max_value = 20.0
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: MediaHubCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_crossfade_duration"
        self._attr_device_info = _mh_device_info(entry)

    @property
    def native_value(self) -> float:
        data: dict[str, Any] = self.coordinator.data or {}
        try:
            return float(data.get("crossfade_duration", 6.0))
        except (TypeError, ValueError):
            return 6.0

    async def async_set_native_value(self, value: float) -> None:
        clamped = max(0.0, min(20.0, float(value)))
        if self.coordinator.data is None:
            self.coordinator.data = {}
        self.coordinator.data["crossfade_duration"] = clamped
        if self.hass is not None:
            self.async_write_ha_state()


def build_media_hub_selects(
    coordinator: MediaHubCoordinator, entry: ConfigEntry
) -> list[MediaHubSelectEntity]:
    """Return Media Hub automix & DSP select entities."""
    return [
        MediaHubSelectEntity(
            coordinator,
            entry,
            "automix_mode",
            "Automix Mode",
            list(AUTOMIX_MODES),
            "album_gapless_aware",
        ),
        MediaHubSelectEntity(
            coordinator,
            entry,
            "dsp_preset",
            "DSP Preset",
            list(DSP_PRESETS),
            "flat",
        ),
    ]
