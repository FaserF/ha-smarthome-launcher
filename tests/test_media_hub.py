"""Tests for absorbed Media Hub (ha-revera) functionality."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant import config_entries
from homeassistant.components.media_player import MediaPlayerState
from homeassistant.components.media_source import MediaSourceItem
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.const import (
    CONF_API_KEY,
    CONF_AUDIO_FORMAT,
    CONF_DEVICE_NAME,
    CONF_HOST,
    CONF_PORT,
    CONF_SETUP_MODE,
    CONF_WEBHOOK_ID,
    DATA_MEDIA_HUB_MAP,
    DOMAIN,
    SERVICE_CREATE_TOGETHER_SESSION,
    SERVICE_INSTALL_EXTENSION,
    SERVICE_JOIN_TOGETHER_SESSION,
    SERVICE_PLAY_DEEP_LINK,
    SERVICE_PLAY_URI,
    SERVICE_TRANSFER_PLAYLIST,
    SETUP_MODE_MEDIA_HUB,
    SETUP_MODE_MEDIA_HUB_COMPANION,
)
from custom_components.smarthome_launcher.exceptions import InvalidAuth
from custom_components.smarthome_launcher.media_hub_coordinator import (
    MediaHubCoordinator,
)
from custom_components.smarthome_launcher.media_hub_entities import (
    MEDIA_HUB_SENSORS,
    MediaHubAdMuteBinarySensor,
    MediaHubCrossfadeNumber,
    MediaHubMuteSwitch,
    MediaHubPlayerEntity,
    MediaHubSensorEntity,
    build_media_hub_selects,
)
from custom_components.smarthome_launcher.media_source import (
    SmartHomeLauncherMediaSource,
)


async def test_config_flow_media_hub_success(hass: HomeAssistant) -> None:
    """Test valid media_hub config flow creates entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    assert "media_hub" in result["menu_options"]
    assert "media_hub_companion" in result["menu_options"]

    with patch(
        "custom_components.smarthome_launcher.config_flow.async_probe_media_hub_host",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "media_hub"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "media_hub"

    with (
        patch(
            "custom_components.smarthome_launcher.config_flow.async_probe_media_hub_host",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "custom_components.smarthome_launcher.config_flow.MediaHubApiClient.get_status",
            new_callable=AsyncMock,
            return_value={
                "service": "media-hub",
                "capabilities": {"spotify_cdp": "ok"},
            },
        ),
        patch(
            "custom_components.smarthome_launcher.async_setup_entry",
            new_callable=AsyncMock,
            return_value=True,
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "127.0.0.1", CONF_PORT: 8198, CONF_API_KEY: "test-key"},
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SETUP_MODE] == SETUP_MODE_MEDIA_HUB
    assert result["data"][CONF_HOST] == "127.0.0.1"
    assert result["options"][CONF_AUDIO_FORMAT] == "flac"


async def test_config_flow_media_hub_invalid_auth(hass: HomeAssistant) -> None:
    """Test invalid_auth error surfaced during media_hub config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch(
        "custom_components.smarthome_launcher.config_flow.async_probe_media_hub_host",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "media_hub"}
        )
    with (
        patch(
            "custom_components.smarthome_launcher.config_flow.async_probe_media_hub_host",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "custom_components.smarthome_launcher.config_flow.MediaHubApiClient.get_status",
            new_callable=AsyncMock,
            side_effect=InvalidAuth("unauthorized"),
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "127.0.0.1", CONF_PORT: 8198, CONF_API_KEY: "bad"},
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_config_flow_media_hub_companion(hass: HomeAssistant) -> None:
    """Test webhook companion config flow creates entry with webhook ID."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "media_hub_companion"}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_DEVICE_NAME: "Pixel Revera"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SETUP_MODE] == SETUP_MODE_MEDIA_HUB_COMPANION
    assert result["data"][CONF_WEBHOOK_ID]


async def test_companion_webhook_and_player_entity(hass: HomeAssistant) -> None:
    """Test webhook state updates and queued playback commands."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Revera Companion",
        data={
            CONF_SETUP_MODE: SETUP_MODE_MEDIA_HUB_COMPANION,
            CONF_DEVICE_NAME: "Revera Companion",
            CONF_WEBHOOK_ID: "wid-123",
        },
    )
    entry.add_to_hass(hass)
    coord = MediaHubCoordinator(hass, None, entry)
    player = MediaHubPlayerEntity(coord, entry)
    assert player.state is MediaPlayerState.IDLE

    resp = coord.handle_companion_webhook(
        {
            "playback": {
                "state": "playing",
                "track": {"name": "Song A", "artist": "Artist A"},
                "duration_ms": 180000,
                "position_ms": 15000,
            }
        }
    )
    assert resp == {"ok": True, "commands": []}
    assert player.state is MediaPlayerState.PLAYING
    assert player.media_title == "Song A"
    assert player.media_artist == "Artist A"

    await player.async_media_pause()
    polled = coord.handle_companion_webhook({"state": "paused"})
    assert polled["commands"] == [{"action": "pause"}]
    assert player.state is MediaPlayerState.PAUSED


async def test_media_hub_entities_and_services(hass: HomeAssistant) -> None:
    """Test Media Hub sensors, binary_sensor, switch, selects, number, and 6 services."""
    client = MagicMock()
    client.send_command = AsyncMock(return_value={"ok": True})
    client.install_extension = AsyncMock(return_value={"ok": True})
    client.create_together_room = AsyncMock(return_value={"id": "room-1"})
    client.join_together_room = AsyncMock(return_value={"ok": True})
    client.export_m3u = AsyncMock(return_value={"ok": True})
    client.get_status = AsyncMock(
        return_value={"service": "media-hub", "capabilities": {"spotify_cdp": "ready"}}
    )
    client.get_playback_state = AsyncMock(
        return_value={"state": "playing", "ad_muted": True, "is_muted": False}
    )
    client.list_extensions = AsyncMock(
        return_value={"extensions": [{"id": "ext1"}, {"id": "ext2"}]}
    )
    client.get_cast_devices = AsyncMock(return_value=[])
    client.stream_url = MagicMock(
        return_value="http://127.0.0.1:8198/api/v1/audio/stream?fmt=flac"
    )

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Media Hub",
        data={
            CONF_SETUP_MODE: SETUP_MODE_MEDIA_HUB,
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 8198,
        },
        options={CONF_AUDIO_FORMAT: "flac"},
    )
    entry.add_to_hass(hass)
    coord = MediaHubCoordinator(hass, client, entry)
    coord.async_set_updated_data(await coord._async_update_data())

    sensors = {
        desc.key: MediaHubSensorEntity(coord, entry, desc).native_value
        for desc in MEDIA_HUB_SENSORS
    }
    assert sensors == {
        "connection_state": "connected",
        "loaded_extensions": 2,
        "spotify_cdp_capability": "ready",
    }

    ad_mute = MediaHubAdMuteBinarySensor(coord, entry)
    assert ad_mute.is_on is True

    mute_sw = MediaHubMuteSwitch(coord, entry)
    assert mute_sw.is_on is False
    await mute_sw.async_turn_on()
    client.send_command.assert_called_with("mute")

    selects = build_media_hub_selects(coord, entry)
    assert len(selects) == 2
    await selects[0].async_select_option("smart_dj_bass_swap")
    assert selects[0].current_option == "smart_dj_bass_swap"

    crossfade = MediaHubCrossfadeNumber(coord, entry)
    await crossfade.async_set_native_value(12.5)
    assert crossfade.native_value == 12.5

    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})[entry.entry_id] = coord
    from custom_components.smarthome_launcher.services import async_register_services

    async_register_services(hass)

    await hass.services.async_call(
        DOMAIN, SERVICE_PLAY_URI, {"uri": "spotify:track:1"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, SERVICE_PLAY_DEEP_LINK, {"uri": "mediahub://track/2"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN,
        SERVICE_INSTALL_EXTENSION,
        {"extension_id": "io.github.faserf.ha_revera_companion"},
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN, SERVICE_CREATE_TOGETHER_SESSION, {"name": "Party"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, SERVICE_JOIN_TOGETHER_SESSION, {"room_id": "room-1"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN,
        SERVICE_TRANSFER_PLAYLIST,
        {"name": "Mix", "tracks": ["spotify:track:1"]},
        blocking=True,
    )
    client.install_extension.assert_awaited_once()
    await coord.async_shutdown()
    client.create_together_room.assert_awaited_once_with("Party")
    client.join_together_room.assert_awaited_once_with("room-1")
    client.export_m3u.assert_awaited_once_with("Mix", ["spotify:track:1"])


async def test_media_source_browse_and_resolve(hass: HomeAssistant) -> None:
    """Test MediaSource browsing and live/track resolution."""
    client = MagicMock()
    client.stream_url = MagicMock(
        return_value="http://127.0.0.1:8198/api/v1/audio/stream?fmt=flac"
    )
    client.resolve_audio = AsyncMock(
        return_value={
            "source": {
                "result": {"url": "https://cdn/audio.mp3", "mimeType": "audio/mpeg"}
            }
        }
    )
    client.get_library = AsyncMock(
        return_value={
            "bridge": {"items": [{"uri": "spotify:playlist:1", "name": "Chill"}]}
        }
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_SETUP_MODE: SETUP_MODE_MEDIA_HUB},
        options={CONF_AUDIO_FORMAT: "flac"},
    )
    entry.add_to_hass(hass)
    coord = MediaHubCoordinator(hass, client, entry)
    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})[entry.entry_id] = coord

    source = SmartHomeLauncherMediaSource(hass)
    root = await source.async_browse_media(MediaSourceItem(hass, DOMAIN, "", None))
    assert [c.identifier for c in root.children or []] == [
        "live_stream",
        "playlists",
        "liked",
    ]
    pl = await source.async_browse_media(
        MediaSourceItem(hass, DOMAIN, "playlists", None)
    )
    assert len(pl.children or []) == 1
    assert pl.children[0].title == "Chill"

    live = await source.async_resolve_media(
        MediaSourceItem(hass, DOMAIN, "live_stream", None)
    )
    assert live.mime_type == "audio/flac"

    resolved = await source.async_resolve_media(
        MediaSourceItem(hass, DOMAIN, "spotify:track:99", None)
    )
    assert resolved.url == "https://cdn/audio.mp3"
    assert resolved.mime_type == "audio/mpeg"


def test_package_extensions_script(tmp_path: Path) -> None:
    """Test scripts/package_extensions.py builds smarthome_launcher.zip and 4 extension zips."""
    scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        import package_extensions

        artifacts = package_extensions.build_packages(out_dir=tmp_path)
    finally:
        sys.path.remove(str(scripts_dir))

    names = {p.name for p in artifacts}
    assert "smarthome_launcher.zip" in names
    assert "index.json" in names
    assert "io.github.faserf.ha_revera_companion.zip" in names
    assert "io.github.faserf.group_sessions_sync.zip" in names
    assert "io.github.faserf.ytmusic_cli_bridge.zip" in names
    assert "io.github.faserf.soundcloud_cli_bridge.zip" in names

    idx = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    for ext in idx["extensions"]:
        assert "ha-smarthome-launcher" in ext["url"]
        assert len(ext["sha256"]) == 64

    with zipfile.ZipFile(tmp_path / "smarthome_launcher.zip") as zf:
        assert "manifest.json" in zf.namelist()
