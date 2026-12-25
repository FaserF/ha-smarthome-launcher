"""Media Player platform replacing official Android TV media_player."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    BrowseError,
    BrowseMedia,
    MediaClass,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DATA_MEDIA_HUB_MAP, DOMAIN
from .entity import SmartHomeLauncherEntity

_SUPPORTED_FEATURES = (
    MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.SEEK
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA
)

_BrowseCat = tuple[str, str, MediaClass, MediaType, MediaClass, MediaType]

_BROWSE_CATEGORIES: tuple[_BrowseCat, ...] = (
    (
        "super_media_hub",
        "Super-Media-Hub",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        MediaClass.PLAYLIST,
        MediaType.MUSIC,
    ),
    (
        "music",
        "Music",
        MediaClass.DIRECTORY,
        MediaType.MUSIC,
        MediaClass.TRACK,
        MediaType.MUSIC,
    ),
    (
        "live_tv",
        "Live TV",
        MediaClass.DIRECTORY,
        MediaType.CHANNELS,
        MediaClass.CHANNEL,
        MediaType.CHANNEL,
    ),
    (
        "cinema",
        "Cinema Continue Watching",
        MediaClass.DIRECTORY,
        MediaType.VIDEO,
        MediaClass.MOVIE,
        MediaType.MOVIE,
    ),
    (
        "routines",
        "Routines",
        MediaClass.DIRECTORY,
        MediaType.PLAYLIST,
        MediaClass.APP,
        MediaType.PLAYLIST,
    ),
)

_BROWSE_CAT_MAP: dict[str, _BrowseCat] = {c[0]: c for c in _BROWSE_CATEGORIES}

_BROWSE_ALIASES: dict[str, str] = {
    "media_hub": "super_media_hub",
    "super-media-hub": "super_media_hub",
    "continue_watching": "cinema",
    "cinema_continue_watching": "cinema",
    "tv": "live_tv",
}


def _safe_media_class(raw: Any, fallback: MediaClass) -> MediaClass | str:
    if isinstance(raw, MediaClass):
        return raw
    if isinstance(raw, str) and raw.strip():
        val = raw.strip().lower()
        for member in MediaClass:
            if member.value == val:
                return member
        return val
    return fallback


def _safe_media_type(raw: Any, fallback: MediaType) -> MediaType | str:
    if isinstance(raw, MediaType):
        return raw
    if isinstance(raw, str) and raw.strip():
        val = raw.strip().lower()
        for member in MediaType:
            if member.value == val:
                return member
        return val
    return fallback


def _item_to_browse_media(
    item: dict[str, Any],
    default_class: MediaClass,
    default_type: MediaType,
) -> BrowseMedia | None:
    content_id = str(
        item.get("media_content_id")
        or item.get("media_id")
        or item.get("uri")
        or item.get("id")
        or ""
    ).strip()
    if not content_id:
        return None
    title = str(item.get("title") or item.get("name") or content_id).strip()
    thumb = item.get("thumbnail") or item.get("artwork_url") or item.get("image")
    return BrowseMedia(
        media_class=_safe_media_class(item.get("media_class"), default_class),
        media_content_id=content_id,
        media_content_type=_safe_media_type(
            item.get("media_content_type") or item.get("type"), default_type
        ),
        title=title,
        can_play=bool(item.get("can_play", True)),
        can_expand=bool(item.get("can_expand", False)),
        thumbnail=str(thumb).strip() if thumb else None,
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
    _attr_media_image_remotely_accessible = True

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

    async def async_media_seek(self, position: float) -> None:
        pos = max(0.0, float(position))
        await self.coordinator.hub.async_media_command(
            "seek",
            position=pos,
            position_ms=round(pos * 1000),
        )

    async def async_set_volume_level(self, volume: float) -> None:
        vol = max(0.0, min(1.0, float(volume)))
        await self.coordinator.hub.async_media_command("volume_set", volume_level=vol)

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        if media_source.is_media_source_id(media_id):
            play_item = await media_source.async_resolve_media(
                self.hass, media_id, self.entity_id
            )
            media_id = play_item.url
            media_type = play_item.mime_type

        norm_type = str(media_type).lower()
        if norm_type == MediaType.APP.value or media_id.startswith("app://"):
            raw_target = media_id.removeprefix("app://")
            apps = self.coordinator.data.installed_apps
            pkg = next(
                (
                    p
                    for p, label in apps.items()
                    if label == raw_target or p == raw_target
                ),
                raw_target,
            )
            await self.coordinator.hub.async_launch_app(pkg)
            return

        payload: dict[str, Any] = {
            "media_type": str(media_type),
            "media_id": media_id,
        }
        enqueue = kwargs.get("enqueue")
        if enqueue is not None:
            payload["enqueue"] = str(enqueue)
        await self.coordinator.hub.async_media_command("play_media", **payload)

    def _media_library_items(self, canonical_key: str) -> list[dict[str, Any]]:
        library = self.coordinator.data.media_library
        keys = [canonical_key] + [
            alias
            for alias, target in _BROWSE_ALIASES.items()
            if target == canonical_key
        ]
        items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for key in keys:
            for raw in library.get(key, ()):
                raw_id = str(
                    raw.get("media_content_id")
                    or raw.get("media_id")
                    or raw.get("uri")
                    or raw.get("id")
                    or ""
                ).strip()
                if raw_id and raw_id not in seen:
                    seen.add(raw_id)
                    items.append(raw)
        return items

    def _default_hub_children(self) -> list[BrowseMedia]:
        if not self.hass or not self.hass.data.get(DATA_MEDIA_HUB_MAP):
            return []
        return [
            BrowseMedia(
                media_class=MediaClass.MUSIC,
                media_content_id=f"media-source://{DOMAIN}/live_stream",
                media_content_type=MediaType.MUSIC,
                title="Live Hub Audio Stream",
                can_play=True,
                can_expand=False,
            ),
            BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id=f"media-source://{DOMAIN}/playlists",
                media_content_type=MediaType.PLAYLIST,
                title="Playlists",
                can_play=False,
                can_expand=True,
            ),
            BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id=f"media-source://{DOMAIN}/liked",
                media_content_type=MediaType.MUSIC,
                title="Liked Tracks",
                can_play=False,
                can_expand=True,
            ),
        ]

    async def async_browse_media(
        self,
        media_content_type: MediaType | str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        """Browse launcher media library, Super-Media-Hub, Live TV, Cinema, and Routines."""
        raw_id = (media_content_id or "").strip()
        if raw_id and media_source.is_media_source_id(raw_id):
            return await media_source.async_browse_media(self.hass, raw_id)

        library = self.coordinator.data.media_library
        if not raw_id or raw_id == "root":
            children: list[BrowseMedia] = [
                BrowseMedia(
                    media_class=cat_class,
                    media_content_id=cat_id,
                    media_content_type=cat_type,
                    title=cat_title,
                    can_play=False,
                    can_expand=True,
                )
                for cat_id, cat_title, cat_class, cat_type, _, _ in _BROWSE_CATEGORIES
            ]
            known = set(_BROWSE_CAT_MAP) | set(_BROWSE_ALIASES)
            for extra_key, extra_items in library.items():
                if extra_key not in known and extra_items:
                    children.append(
                        BrowseMedia(
                            media_class=MediaClass.DIRECTORY,
                            media_content_id=extra_key,
                            media_content_type=MediaType.PLAYLIST,
                            title=extra_key.replace("_", " ").title(),
                            can_play=False,
                            can_expand=True,
                        )
                    )
            return BrowseMedia(
                media_class=MediaClass.DIRECTORY,
                media_content_id="root",
                media_content_type=MediaType.APPS,
                title=self.coordinator.data.device_name or "Smart Home Launcher",
                can_play=False,
                can_expand=True,
                children_media_class=MediaClass.DIRECTORY,
                children=children,
            )

        norm_key = raw_id.lower()
        canonical = _BROWSE_ALIASES.get(norm_key, norm_key)
        cat_meta = _BROWSE_CAT_MAP.get(canonical)
        raw_items = self._media_library_items(canonical)
        if cat_meta is None and not raw_items:
            raise BrowseError(f"Media not found: {media_content_type}/{raw_id}")

        if cat_meta is not None:
            _, cat_title, cat_class, cat_type, item_class, item_type = cat_meta
        else:
            cat_title = canonical.replace("_", " ").title()
            cat_class = MediaClass.DIRECTORY
            cat_type = MediaType.PLAYLIST
            item_class = MediaClass.TRACK
            item_type = MediaType.MUSIC

        parsed_children: list[BrowseMedia] = []
        for raw_item in raw_items:
            node = _item_to_browse_media(raw_item, item_class, item_type)
            if node is not None:
                parsed_children.append(node)
        if canonical == "super_media_hub" and not parsed_children:
            parsed_children = self._default_hub_children()

        return BrowseMedia(
            media_class=cat_class,
            media_content_id=canonical,
            media_content_type=cat_type,
            title=cat_title,
            can_play=False,
            can_expand=True,
            children_media_class=item_class,
            children=parsed_children,
        )
