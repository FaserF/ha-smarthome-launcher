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
    hass: HomeAssistant, *, hub: TransportHub | None = None
) -> tuple[SmartHomeLauncherCoordinator, SmartHomeLauncherMediaPlayer]:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Living Room TV",
        data={
            CONF_HOST: "192.0.2.70",
            CONF_DEVICE_ID: "tv-wave2c",
            CONF_DEVICE_NAME: "Living Room TV",
        },
    )
    entry.add_to_hass(hass)
    coord = SmartHomeLauncherCoordinator(hass, entry, hub or TransportHub())
    player = SmartHomeLauncherMediaPlayer(coord)
    player.hass = hass
    player.entity_id = "media_player.living_room_tv"
    return coord, player


def test_supported_features_include_media_parity_flags(hass: HomeAssistant) -> None:
    """Verify PLAY_MEDIA, BROWSE_MEDIA, SEEK, VOLUME_SET and transport flags."""
    _, player = _make_player(hass)
    features = player.supported_features
    assert features is not None
    expected = (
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
    )
    for flag in expected:
        assert features & flag, f"Missing feature {flag}"


def test_rich_telemetry_and_extra_state_attributes(hass: HomeAssistant) -> None:
    """Verify duration, position, timestamp, album, picture, app_name, and extra attrs."""
    coord, player = _make_player(hass)
    ts = datetime(2026, 12, 25, 12, 30, 0, tzinfo=UTC)

    coord.handle_push_event(
        {
            "type": "media",
            "data": {
                "routine_studio_ready": True,
                "visual_mode": "cinema",
                "media": {
                    "state": "playing",
                    "title": "Track One",
                    "artist": "Artist A",
                    "app_name": "Cinema Player",
                    "media_source": "jellyfin",
                    "media_album_name": "Album X",
                    "media_image_url": "https://example.invalid/cover.jpg",
                    "duration_ms": 245000,
                    "position_ms": 62000,
                    "position_updated_at": ts.isoformat(),
                },
            },
        }
    )
    assert player.state == MediaPlayerState.PLAYING
    assert player.app_name == "Cinema Player"
    assert player.media_album_name == "Album X"
    assert player.media_duration == 245
    assert player.media_position == 62
    assert player.media_position_updated_at == ts
    assert player.media_image_url == "https://example.invalid/cover.jpg"
    assert player.entity_picture == "https://example.invalid/cover.jpg"
    assert player.extra_state_attributes == {
        "media_source": "jellyfin",
        "visual_mode": "cinema",
        "routine_studio_ready": True,
    }

    mqtt = MqttTransport(
        hass,
        "tv-wave2c",
        on_event=lambda ev, data: coord.handle_push_event({"type": ev, "data": data}),
    )
    mqtt._handle_message(
        SimpleNamespace(topic="faserf/tv-wave2c/media_player/state", payload=b"paused")
    )
    mqtt._handle_message(
        SimpleNamespace(
            topic="faserf/tv-wave2c/media_player/attributes",
            payload=json.dumps(
                {
                    "album": "MQTT Album",
                    "app_name": "Music Companion",
                    "media_source": "spotify",
                    "visual_mode": "ambient",
                    "routine_studio_ready": False,
                    "duration": 300,
                    "position": 90,
                    "entity_picture": "https://example.invalid/mqtt.png",
                }
            ).encode("utf-8"),
        )
    )
    assert player.state == MediaPlayerState.PAUSED
    assert player.app_name == "Music Companion"
    assert player.media_album_name == "MQTT Album"
    assert player.media_duration == 300
    assert player.media_position == 90
    assert player.media_position_updated_at is not None
    assert player.entity_picture == "https://example.invalid/mqtt.png"
    attrs_mqtt = player.extra_state_attributes
    assert attrs_mqtt["media_source"] == "spotify"
    assert attrs_mqtt["visual_mode"] == "ambient"
    assert attrs_mqtt["routine_studio_ready"] is False
    assert "paused_at" in attrs_mqtt

    coord.data.routine_studio_ready = None
    coord.data.capabilities = ["routine_studio"]
    assert player.extra_state_attributes["routine_studio_ready"] is True
    coord.handle_push_event({"type": "availability", "data": {"online": False}})
    assert player.state == MediaPlayerState.OFF
    assert player.entity_picture is None


async def test_seek_volume_and_structured_play_media(hass: HomeAssistant) -> None:
    """Verify seek, volume_set, and structured play_media (provider/mode) dispatch."""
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
    hub.async_media_command.assert_awaited_with(
        "volume_set", volume=0.65, volume_level=0.65
    )
    await player.async_set_volume_level(1.8)
    hub.async_media_command.assert_awaited_with(
        "volume_set", volume=1.0, volume_level=1.0
    )

    await player.async_play_media(
        MediaType.MOVIE,
        "jellyfin://item/42",
        enqueue="replace",
        extra={"provider": "jellyfin", "mode": "cinema"},
    )
    hub.async_media_command.assert_awaited_with(
        "play_media",
        media_type="movie",
        media_id="jellyfin://item/42",
        provider="jellyfin",
        mode="cinema",
        enqueue="replace",
    )

    for m_type, m_id, provider, mode in (
        (MediaType.VIDEO, "https://youtu.be/dQw4w9WgXcQ", "youtube", "video"),
        (MediaType.MUSIC, "radio://station/ambient-fm", "radio", "radio"),
        (MediaType.CHANNEL, "channel://news-hd", "live_tv", "live_tv"),
        (MediaType.MUSIC, "spotify:track:abc123", "spotify", "music"),
    ):
        await player.async_play_media(m_type, m_id)
        hub.async_media_command.assert_awaited_with(
            "play_media",
            media_type=str(m_type),
            media_id=m_id,
            provider=provider,
            mode=mode,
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
            provider="media_hub",
            mode="music",
        )


async def test_browse_media_tree_sections_and_hub_bridge(hass: HomeAssistant) -> None:
    """Verify Super-Media-Hub and Music Companion BrowseMedia hierarchy."""
    coord, player = _make_player(hass)
    coord.handle_push_event(
        {
            "type": "status",
            "data": {
                "media_library": {
                    "continue_watching": [{"id": "cinema://cw/1", "title": "Solaris"}],
                    "cinema": [{"id": "jellyfin://movie/9", "title": "Arrival"}],
                    "youtube": [{"id": "youtube://vid/1", "title": "4K Scenic"}],
                    "live_tv": [
                        {
                            "uri": "channel://news",
                            "name": "World News",
                            "media_class": "channel",
                            "media_content_type": "channel",
                        }
                    ],
                    "radio": [{"id": "radio://lofi", "title": "Lo-Fi Radio"}],
                    "podcasts": [{"id": "pod:1", "title": "Weekly Tech"}],
                }
            },
        }
    )

    root = await player.async_browse_media()
    assert root.can_expand is True and root.children is not None
    root_ids = [c.media_content_id for c in root.children]
    assert root_ids[:2] == ["super_media_hub", "music_companion"]
    assert "podcasts" in root_ids

    hub_sec = await player.async_browse_media(MediaType.VIDEO, "super_media_hub")
    assert hub_sec.title == "Super-Media-Hub" and hub_sec.children is not None
    assert [c.media_content_id for c in hub_sec.children] == [
        "continue_watching",
        "cinema",
        "youtube",
        "live_tv",
    ]

    music_sec = await player.async_browse_media(MediaType.MUSIC, "music_companion")
    assert music_sec.title == "Music Companion" and music_sec.children is not None
    assert [c.media_content_id for c in music_sec.children] == [
        "library",
        "liked",
        "radio",
        "playlists",
    ]

    cw = await player.async_browse_media(MediaType.VIDEO, "continue_watching")
    assert cw.children and [c.title for c in cw.children] == ["Solaris"]
    cinema = await player.async_browse_media(MediaType.MOVIE, "cinema")
    assert cinema.children and cinema.children[0].media_class == MediaClass.MOVIE
    yt = await player.async_browse_media(MediaType.VIDEO, "youtube")
    assert yt.children and yt.children[0].title == "4K Scenic"
    live_tv = await player.async_browse_media(MediaType.CHANNELS, "live_tv")
    assert live_tv.children and live_tv.children[0].media_class == MediaClass.CHANNEL
    radio = await player.async_browse_media(MediaType.MUSIC, "radio")
    assert radio.children and radio.children[0].title == "Lo-Fi Radio"

    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})["hub-1"] = MagicMock()
    lib = await player.async_browse_media(MediaType.MUSIC, "library")
    liked = await player.async_browse_media(MediaType.MUSIC, "liked")
    pls = await player.async_browse_media(MediaType.PLAYLIST, "playlists")
    assert (
        lib.children
        and lib.children[0].media_content_id == f"media-source://{DOMAIN}/live_stream"
    )
    assert (
        liked.children
        and liked.children[0].media_content_id == f"media-source://{DOMAIN}/liked"
    )
    assert (
        pls.children
        and pls.children[0].media_content_id == f"media-source://{DOMAIN}/playlists"
    )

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
    mqtt = MagicMock(
        connected=True, async_media_command=AsyncMock(side_effect=CannotConnect("down"))
    )
    comp = MagicMock(token="tok", async_media_command=AsyncMock())
    remote = MagicMock(connected=True, async_launch_app=AsyncMock())
    adb = MagicMock(
        async_shell=AsyncMock(return_value=""), async_launch_app=AsyncMock()
    )

    hub = TransportHub(mqtt=mqtt, companion=comp, remote_v2=remote, adb=adb)
    assert await hub.async_media_command("seek", position=10.0) == TRANSPORT_COMPANION
    comp.async_media_command.assert_awaited_once_with("seek", position=10.0)

    comp.async_media_command = AsyncMock(side_effect=CannotConnect("comp down"))
    assert (
        await hub.async_media_command(
            "play_media", media_type="video", media_id="https://example.invalid/v.mp4"
        )
        == TRANSPORT_REMOTE_V2
    )
    remote.async_launch_app.assert_awaited_once_with("https://example.invalid/v.mp4")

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
    with pytest.raises(CannotConnect):
        await hub.async_media_command("seek", position=5.0)

    resp = MagicMock(
        status=200,
        content_type="application/json",
        text=AsyncMock(return_value='{"ok": true}'),
    )
    cm = MagicMock(
        __aenter__=AsyncMock(return_value=resp), __aexit__=AsyncMock(return_value=False)
    )
    session = MagicMock(request=MagicMock(return_value=cm))
    client = CompanionClient(session, "192.0.2.20", token="t")
    await client.async_media_command("volume_set", volume=0.4, volume_level=0.4)
    assert session.request.call_args.args[:2] == (
        "POST",
        "http://192.0.2.20:8765/api/v1/media/command",
    )
    assert session.request.call_args.kwargs["json"] == {
        "action": "volume_set",
        "volume": 0.4,
        "volume_level": 0.4,
    }
