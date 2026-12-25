"""Tests for SmartHomeLauncherMediaPlayer features, browsing, telemetry, and routing."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.media_player import (
    BrowseError,
    BrowseMedia,
    MediaClass,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_HOST,
    DATA_MEDIA_HUB_MAP,
    DOMAIN,
    TRANSPORT_ADB,
    TRANSPORT_COMPANION,
    TRANSPORT_MQTT,
    TRANSPORT_REMOTE_V2,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.exceptions import CannotConnect
from custom_components.smarthome_launcher.media_player import (
    SmartHomeLauncherMediaPlayer,
)
from custom_components.smarthome_launcher.transport_companion import CompanionClient
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.transport_mqtt import MqttTransport


def _make_player(
    hass: HomeAssistant,
    *,
    hub: TransportHub | None = None,
) -> tuple[SmartHomeLauncherCoordinator, SmartHomeLauncherMediaPlayer]:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Living Room TV",
        data={
            CONF_HOST: "192.0.2.70",
            CONF_DEVICE_ID: "tv-wave7e",
            CONF_DEVICE_NAME: "Living Room TV",
        },
    )
    entry.add_to_hass(hass)
    coord = SmartHomeLauncherCoordinator(hass, entry, hub or TransportHub())
    player = SmartHomeLauncherMediaPlayer(coord)
    player.hass = hass
    player.entity_id = "media_player.living_room_tv"
    return coord, player


def test_supported_features_include_wave7e_flags(hass: HomeAssistant) -> None:
    """Verify PLAY_MEDIA, BROWSE_MEDIA, SEEK, VOLUME_SET and transport flags."""
    _, player = _make_player(hass)
    features = player.supported_features
    assert features is not None
    for flag in (
        MediaPlayerEntityFeature.PAUSE,
        MediaPlayerEntityFeature.PLAY,
        MediaPlayerEntityFeature.STOP,
        MediaPlayerEntityFeature.NEXT_TRACK,
        MediaPlayerEntityFeature.PREVIOUS_TRACK,
        MediaPlayerEntityFeature.SEEK,
        MediaPlayerEntityFeature.VOLUME_SET,
        MediaPlayerEntityFeature.VOLUME_STEP,
        MediaPlayerEntityFeature.VOLUME_MUTE,
        MediaPlayerEntityFeature.TURN_ON,
        MediaPlayerEntityFeature.TURN_OFF,
        MediaPlayerEntityFeature.SELECT_SOURCE,
        MediaPlayerEntityFeature.PLAY_MEDIA,
        MediaPlayerEntityFeature.BROWSE_MEDIA,
    ):
        assert features & flag, f"Missing feature {flag}"


def test_rich_telemetry_and_entity_picture(hass: HomeAssistant) -> None:
    """Verify album, duration, position, timestamp, and entity_picture exposure."""
    coord, player = _make_player(hass)
    ts = datetime(2026, 12, 25, 12, 30, 0, tzinfo=UTC)

    # Nested payload with explicit ISO timestamp and alias fields
    coord.handle_push_event(
        {
            "type": "media",
            "data": {
                "media": {
                    "state": "playing",
                    "title": "Track One",
                    "artist": "Artist A",
                    "media_album_name": "Album X",
                    "media_image_url": "https://example.invalid/cover.jpg",
                    "duration_ms": 245000,
                    "position_ms": 62000,
                    "position_updated_at": ts.isoformat(),
                }
            },
        }
    )
    assert player.state == MediaPlayerState.PLAYING
    assert player.media_album_name == "Album X"
    assert player.media_duration == 245
    assert player.media_position == 62
    assert player.media_position_updated_at == ts
    assert player.media_image_url == "https://example.invalid/cover.jpg"
    assert player.entity_picture == "https://example.invalid/cover.jpg"

    # Flat MQTT attributes update
    mqtt = MqttTransport(
        hass,
        "tv-wave7e",
        on_event=lambda ev, data: coord.handle_push_event({"type": ev, "data": data}),
    )
    mqtt._handle_message(
        SimpleNamespace(topic="faserf/tv-wave7e/media_player/state", payload=b"paused")
    )
    mqtt._handle_message(
        SimpleNamespace(
            topic="faserf/tv-wave7e/media_player/attributes",
            payload=json.dumps(
                {
                    "album": "MQTT Album",
                    "duration": 300,
                    "position": 90,
                    "entity_picture": "https://example.invalid/mqtt.png",
                }
            ).encode("utf-8"),
        )
    )
    assert player.state == MediaPlayerState.PAUSED
    assert player.media_album_name == "MQTT Album"
    assert player.media_duration == 300
    assert player.media_position == 90
    assert player.media_position_updated_at is not None
    assert player.entity_picture == "https://example.invalid/mqtt.png"

    # Offline hides entity_picture per HA MediaPlayerEntity contract
    coord.handle_push_event({"type": "availability", "data": {"online": False}})
    assert player.state == MediaPlayerState.OFF
    assert player.entity_picture is None


async def test_seek_volume_and_play_media_commands(hass: HomeAssistant) -> None:
    """Verify seek, volume_set, and play_media delegate cleanly over hub."""
    hub = MagicMock()
    hub.async_media_command = AsyncMock(return_value=TRANSPORT_MQTT)
    hub.async_launch_app = AsyncMock(return_value=TRANSPORT_MQTT)
    coord, player = _make_player(hass, hub=hub)
    coord.data.installed_apps = {"org.jellyfin.androidtv": "Jellyfin"}

    await player.async_media_seek(42.5)
    hub.async_media_command.assert_awaited_with(
        "seek", position=42.5, position_ms=42500
    )

    await player.async_media_seek(-5.0)
    hub.async_media_command.assert_awaited_with("seek", position=0.0, position_ms=0)

    await player.async_set_volume_level(0.65)
    hub.async_media_command.assert_awaited_with("volume_set", volume_level=0.65)

    await player.async_set_volume_level(1.8)
    hub.async_media_command.assert_awaited_with("volume_set", volume_level=1.0)

    await player.async_play_media(
        MediaType.VIDEO, "https://example.invalid/movie.m3u8", enqueue="replace"
    )
    hub.async_media_command.assert_awaited_with(
        "play_media",
        media_type="video",
        media_id="https://example.invalid/movie.m3u8",
        enqueue="replace",
    )

    await player.async_play_media(MediaType.APP, "Jellyfin")
    hub.async_launch_app.assert_awaited_with("org.jellyfin.androidtv")

    await player.async_play_media(MediaType.MUSIC, "app://com.example.radio")
    hub.async_launch_app.assert_awaited_with("com.example.radio")

    resolved = SimpleNamespace(
        url="http://hub.local:8198/stream.flac", mime_type="audio/flac"
    )
    with (
        patch(
            "custom_components.smarthome_launcher.media_player.media_source.is_media_source_id",
            return_value=True,
        ),
        patch(
            "custom_components.smarthome_launcher.media_player.media_source.async_resolve_media",
            new=AsyncMock(return_value=resolved),
        ) as mock_resolve,
    ):
        await player.async_play_media(
            MediaType.MUSIC, f"media-source://{DOMAIN}/live_stream"
        )
        mock_resolve.assert_awaited_once()
        hub.async_media_command.assert_awaited_with(
            "play_media",
            media_type="audio/flac",
            media_id="http://hub.local:8198/stream.flac",
        )


async def test_browse_media_tree_payload_and_hub_fallback(hass: HomeAssistant) -> None:
    """Verify root categories, payload items, alias lookup, hub bridge, and errors."""
    coord, player = _make_player(hass)
    coord.handle_push_event(
        {
            "type": "status",
            "data": {
                "media_library": {
                    "music": [
                        {
                            "id": "track:1",
                            "title": "Ambient Dawn",
                            "thumbnail": "https://example.invalid/t1.jpg",
                        }
                    ],
                    "live_tv": [
                        {
                            "uri": "channel://news",
                            "name": "World News",
                            "media_class": "channel",
                            "media_content_type": "channel",
                        }
                    ],
                    "continue_watching": [{"id": "movie:42", "title": "Solaris"}],
                    "routines": [
                        {"id": "sml://routine/movie_night", "title": "Movie Night"}
                    ],
                    "podcasts": [{"id": "pod:1", "title": "Weekly Tech"}],
                }
            },
        }
    )

    root = await player.async_browse_media()
    assert root.can_expand is True
    assert root.children is not None
    child_ids = [c.media_content_id for c in root.children]
    assert child_ids[:5] == [
        "super_media_hub",
        "music",
        "live_tv",
        "cinema",
        "routines",
    ]
    assert "podcasts" in child_ids

    cinema = await player.async_browse_media(MediaType.VIDEO, "cinema")
    assert cinema.title == "Cinema Continue Watching"
    assert cinema.children is not None
    assert [c.title for c in cinema.children] == ["Solaris"]
    assert cinema.children[0].media_class == MediaClass.MOVIE

    live_tv = await player.async_browse_media(MediaType.CHANNELS, "live_tv")
    assert live_tv.children is not None
    assert live_tv.children[0].media_content_id == "channel://news"
    assert live_tv.children[0].media_class == MediaClass.CHANNEL

    # Super-Media-Hub fallback uses registered Media Hub media-source nodes
    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})["hub-1"] = MagicMock()
    hub_dir = await player.async_browse_media(MediaType.MUSIC, "super_media_hub")
    assert hub_dir.children is not None
    assert [c.media_content_id for c in hub_dir.children] == [
        f"media-source://{DOMAIN}/live_stream",
        f"media-source://{DOMAIN}/playlists",
        f"media-source://{DOMAIN}/liked",
    ]

    # Delegating media-source:// expansion
    fake_ms = BrowseMedia(
        media_class=MediaClass.DIRECTORY,
        media_content_id=f"media-source://{DOMAIN}/playlists",
        media_content_type=MediaType.PLAYLIST,
        title="Playlists",
        can_play=False,
        can_expand=True,
    )
    with patch(
        "custom_components.smarthome_launcher.media_player.media_source.async_browse_media",
        new=AsyncMock(return_value=fake_ms),
    ) as mock_browse:
        res = await player.async_browse_media(
            MediaType.PLAYLIST, f"media-source://{DOMAIN}/playlists"
        )
        assert res.title == "Playlists"
        mock_browse.assert_awaited_once()

    with pytest.raises(BrowseError):
        await player.async_browse_media(MediaType.VIDEO, "nonexistent_bucket")


async def test_transport_hub_and_companion_media_command() -> None:
    """Verify MQTT -> Companion -> Remote v2 -> ADB routing for media commands."""
    mqtt = MagicMock()
    mqtt.connected = True
    mqtt.async_media_command = AsyncMock(side_effect=CannotConnect("mqtt down"))

    comp = MagicMock()
    comp.token = "tok"
    comp.async_media_command = AsyncMock()

    remote = MagicMock()
    remote.connected = True
    remote.async_launch_app = AsyncMock()

    adb = MagicMock()
    adb.async_shell = AsyncMock(return_value="")
    adb.async_launch_app = AsyncMock()

    hub = TransportHub(mqtt=mqtt, companion=comp, remote_v2=remote, adb=adb)
    assert await hub.async_media_command("seek", position=10.0) == TRANSPORT_COMPANION
    comp.async_media_command.assert_awaited_once_with("seek", position=10.0)

    # Companion fails -> Remote v2 fallback for URI play_media
    comp.async_media_command = AsyncMock(side_effect=CannotConnect("comp down"))
    assert (
        await hub.async_media_command(
            "play_media", media_type="video", media_id="https://example.invalid/v.mp4"
        )
        == TRANSPORT_REMOTE_V2
    )
    remote.async_launch_app.assert_awaited_once_with("https://example.invalid/v.mp4")

    # Remote v2 fails -> ADB VIEW intent with shell quoting
    remote.async_launch_app = AsyncMock(side_effect=CannotConnect("rv2 down"))
    assert (
        await hub.async_media_command(
            "play_media", media_type="video", media_id="https://example.invalid/a b"
        )
        == TRANSPORT_ADB
    )
    adb.async_shell.assert_awaited_once_with(
        "am start -a android.intent.action.VIEW -d 'https://example.invalid/a b'"
    )

    # Unsupported seek with no MQTT/Companion raises CannotConnect
    with pytest.raises(CannotConnect):
        await hub.async_media_command("seek", position=5.0)

    # CompanionClient HTTP helper sends POST /api/v1/media/command
    resp = MagicMock()
    resp.status = 200
    resp.content_type = "application/json"
    resp.text = AsyncMock(return_value='{"ok": true}')
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)
    session = MagicMock()
    session.request = MagicMock(return_value=cm)
    client = CompanionClient(session, "192.0.2.20", token="t")
    await client.async_media_command("volume_set", volume_level=0.4)
    session.request.assert_called_once()
    assert session.request.call_args.args[:2] == (
        "POST",
        "http://192.0.2.20:8765/api/v1/media/command",
    )
    assert session.request.call_args.kwargs["json"] == {
        "action": "volume_set",
        "volume_level": 0.4,
    }
