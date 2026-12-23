"""Focused unit tests covering ws_sync, ws_api_handlers, and media_hub_client."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from custom_components.smarthome_launcher.const import DATA_COORDINATOR_MAP, DOMAIN
from custom_components.smarthome_launcher.exceptions import CannotConnect, InvalidAuth
from custom_components.smarthome_launcher.media_hub_client import (
    MediaHubApiClient,
    async_probe_media_hub_host,
    read_local_media_hub_token,
)
from custom_components.smarthome_launcher.models import (
    DeviceVitals,
    LauncherState,
    ProfileInfo,
    UpdateStoreItem,
)
from custom_components.smarthome_launcher.ws_api_handlers import (
    ws_ambient_config,
    ws_ambient_payload,
    ws_briefing_context,
    ws_devices_snapshot,
)
from custom_components.smarthome_launcher.ws_sync import (
    DEFAULT_AMBIENT_SETTINGS,
    async_get_synced_settings,
    async_list_backups,
    async_load_ambient_settings,
    async_record_backup_metadata,
    async_save_ambient_settings,
    async_save_synced_settings,
    sanitize_ambient_settings,
)


def _make_response(status: int = 200, json_data=None, text: str = "") -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.json = AsyncMock(return_value={} if json_data is None else json_data)
    resp.text = AsyncMock(return_value=text)
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm


def _make_store(initial=None) -> MagicMock:
    state = {"data": initial}
    store = MagicMock()

    async def _load():
        return state["data"]

    async def _save(value):
        state["data"] = value

    store.async_load = AsyncMock(side_effect=_load)
    store.async_save = AsyncMock(side_effect=_save)
    return store


def test_sanitize_ambient_settings_clamps_and_defaults() -> None:
    assert sanitize_ambient_settings(None) == DEFAULT_AMBIENT_SETTINGS
    out = sanitize_ambient_settings(
        {
            "interval_seconds": 5,
            "dim_level": 9.9,
            "show_weather": 0,
            "wallpaper_source": "  custom  ",
            "custom_url": "https://example.invalid/" + "a" * 600,
        }
    )
    assert out["interval_seconds"] == 10
    assert out["dim_level"] == 0.95
    assert out["show_weather"] is False
    assert out["wallpaper_source"] == "custom"
    assert len(out["custom_url"]) == 512


@pytest.mark.asyncio
async def test_ws_sync_ambient_settings_and_backups() -> None:
    hass = MagicMock()
    hass.data = {}
    stores: dict[str, MagicMock] = {}

    def _store_for(_hass, key: str) -> MagicMock:
        return stores.setdefault(key, _make_store())

    with patch(
        "custom_components.smarthome_launcher.ws_sync._get_store",
        side_effect=_store_for,
    ):
        loaded = await async_load_ambient_settings(hass)
        assert loaded["interval_seconds"] == 60
        updated = await async_save_ambient_settings(hass, {"interval_seconds": 120})
        assert updated["interval_seconds"] == 120

        saved = await async_save_synced_settings(
            hass,
            "dev1",
            {"theme": "dark", "api_key": "secret", "password": "pw", "token": "tok"},
        )
        assert saved == {"theme": "dark"}
        assert await async_get_synced_settings(hass, "dev1") == {"theme": "dark"}
        assert await async_get_synced_settings(hass) == {"dev1": {"theme": "dark"}}

        assert await async_list_backups(hass, "dev1") == []
        await async_record_backup_metadata(hass, "dev1", {"created_at": "2026-12-23"})
        assert await async_list_backups(hass, "dev1") == [{"created_at": "2026-12-23"}]


@pytest.mark.asyncio
async def test_media_hub_client_endpoints_and_errors() -> None:
    session = MagicMock()
    client = MediaHubApiClient("192.0.2.10", 8198, session, api_key="k")
    assert client.stream_url("mp3").endswith("fmt=mp3&token=k")

    session.request = MagicMock(return_value=_make_response(200, {"ok": True}))
    assert await client.get_status() == {"ok": True}
    assert await client.get_playback_state() == {"ok": True}
    assert await client.send_command("play", volume=50, unused=None) == {"ok": True}
    assert await client.list_extensions() == {"ok": True}
    assert await client.install_extension(ext_id="ext-1") == {"ok": True}
    assert await client.get_library("liked") == {"ok": True}
    assert await client.search("song", limit=5) == {"ok": True}
    assert await client.cast_play("cast-1", "Track") == {"ok": True}
    assert await client.get_pass_qr() == {"ok": True}
    assert await client.resolve_audio("id-1") == {"ok": True}
    assert await client.create_together_room("Room") == {"ok": True}
    assert await client.join_together_room("r1") == {"ok": True}
    assert await client.export_m3u("Mix", []) == {"ok": True}

    session.request = MagicMock(
        return_value=_make_response(200, {"devices": [{"id": "d1"}]})
    )
    assert await client.get_cast_devices() == [{"id": "d1"}]

    session.request = MagicMock(return_value=_make_response(401, text="no"))
    with pytest.raises(InvalidAuth):
        await client.get_status()

    session.request = MagicMock(return_value=_make_response(500, text="boom"))
    with pytest.raises(CannotConnect):
        await client.get_status()

    session.request = MagicMock(side_effect=aiohttp.ClientError("down"))
    with pytest.raises(CannotConnect):
        await client.get_status()

    with patch("asyncio.open_connection", side_effect=OSError("refused")):
        assert await async_probe_media_hub_host(session, timeout=0.01) is None
    assert read_local_media_hub_token(".missing_token_xyz") == ""


@pytest.mark.asyncio
async def test_ws_api_handlers_snapshot_ambient_and_briefing() -> None:
    hass = MagicMock()
    coord = MagicMock()
    coord.config_entry.entry_id = "e1"
    coord.config_entry.options = {}
    coord.data = LauncherState(
        device_id="d1",
        device_name="Living TV",
        device_class="android_tv",
        online=True,
        profiles=[ProfileInfo(profile_id="p1", name="Main", child=False)],
        vitals=DeviceVitals(cpu_percent=12.0),
        updates={
            "u1": UpdateStoreItem(
                item_id="u1", name="App", source="catalog", installed_version="1.0"
            )
        },
    )
    hass.data = {DATA_COORDINATOR_MAP: {"e1": coord}}
    conn = MagicMock()

    ws_devices_snapshot(hass, conn, {"id": 1, "type": f"{DOMAIN}/devices_snapshot"})
    conn.send_result.assert_called_with(
        1, {"ok": True, "devices": conn.send_result.call_args[0][1]["devices"]}
    )
    assert conn.send_result.call_args[0][1]["devices"][0]["device_id"] == "d1"

    with (
        patch(
            "custom_components.smarthome_launcher.ws_api_handlers.async_load_ambient_settings",
            AsyncMock(return_value=dict(DEFAULT_AMBIENT_SETTINGS)),
        ),
        patch(
            "custom_components.smarthome_launcher.ws_api_handlers.async_save_ambient_settings",
            AsyncMock(return_value={**DEFAULT_AMBIENT_SETTINGS, "dim_level": 0.5}),
        ),
        patch(
            "custom_components.smarthome_launcher.ws_api_handlers.build_briefing_context",
            return_value={"items": []},
        ),
    ):
        await ws_ambient_config.__wrapped__(hass, conn, {"id": 2})
        await ws_ambient_config.__wrapped__(
            hass, conn, {"id": 3, "settings": {"dim_level": 0.5}}
        )
        await ws_ambient_payload.__wrapped__(hass, conn, {"id": 4})
        ws_briefing_context(hass, conn, {"id": 5, "entry_id": "e1"})
    assert conn.send_result.call_count == 5
