"""Tests for the Unified Device Mesh relay in ha-smarthome-launcher."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.smarthome_launcher.const import (
    DATA_ACTIVE_WS_SESSIONS,
    DATA_COORDINATOR_MAP,
)
from custom_components.smarthome_launcher.device_mesh_relay import (
    async_dispatch_handoff,
    async_pull_handoff,
    async_push_clipboard,
    async_report_activity,
    async_send_connect_command,
    async_together_action,
    list_mesh_fleet_state,
    resolve_mesh_pending,
)


class _FakeConn:
    def __init__(self, on_send=None) -> None:
        self.sent: list[dict] = []
        self._on_send = on_send

    def send_message(self, msg: dict) -> None:
        self.sent.append(msg)
        if self._on_send is not None:
            self._on_send(msg)


def _make_hass(conns: dict[str, _FakeConn] | None = None) -> SimpleNamespace:
    coords = {
        "e1": SimpleNamespace(
            config_entry=SimpleNamespace(data={"device_id": "phone-1"}),
            data=SimpleNamespace(
                device_id="phone-1",
                device_name="Phone",
                device_class="phone",
                online=True,
                active_transport="ha_ws",
                launcher_version="1.0",
            ),
            companion_transport=None,
        ),
        "e2": SimpleNamespace(
            config_entry=SimpleNamespace(data={"device_id": "tv-1"}),
            data=SimpleNamespace(
                device_id="tv-1",
                device_name="Living TV",
                device_class="android_tv",
                online=True,
                active_transport="ha_ws",
                launcher_version="1.0",
            ),
            companion_transport=None,
        ),
    }
    sessions = {k: (v, 1) for k, v in (conns or {}).items()}
    return SimpleNamespace(
        data={DATA_COORDINATOR_MAP: coords, DATA_ACTIVE_WS_SESSIONS: sessions},
        services=SimpleNamespace(async_call=AsyncMock()),
    )


def test_activity_report_and_fleet_enrichment() -> None:
    phone = _FakeConn()
    tv = _FakeConn()
    hass = _make_hass({"phone-1": phone, "tv-1": tv})

    sent = async_report_activity(
        hass,
        "phone-1",
        {"appId": "music_hub", "kind": "music_audio", "title": "Track A", "playback": {"title": "Track A", "isPlaying": True}},
    )
    assert sent == 1
    assert len(phone.sent) == 0
    assert len(tv.sent) == 1
    assert tv.sent[0]["event"]["type"] == "mesh_activity_updated"

    snap = list_mesh_fleet_state(hass)
    by_id = {d["deviceId"]: d for d in snap["devices"]}
    assert by_id["phone-1"]["activeActivity"]["title"] == "Track A"


@pytest.mark.asyncio
async def test_connect_command_ha_media_player_and_ws_rpc() -> None:
    hass = _make_hass()
    res = await async_send_connect_command(
        hass, "phone-1", "media_player.living_room", {"action": "seek", "numberValue": 12500}
    )
    assert res["ok"] is True
    assert res["transport"] == "home_assistant"
    hass.services.async_call.assert_awaited_once_with(
        "media_player", "media_seek", {"entity_id": "media_player.living_room", "seek_position": 12.5}, blocking=True
    )

    def _reply(msg: dict) -> None:
        req_id = msg["event"]["request_id"]
        asyncio.get_running_loop().call_soon(
            resolve_mesh_pending,
            hass,
            req_id,
            {"handoffId": req_id, "targetDeviceId": "tv-1", "ok": True, "message": "Paused"},
        )

    tv = _FakeConn(on_send=_reply)
    hass.data[DATA_ACTIVE_WS_SESSIONS]["tv-1"] = (tv, 2)
    ws_res = await async_send_connect_command(hass, "phone-1", "tv-1", {"action": "pause"})
    assert ws_res["ok"] is True
    assert ws_res["message"] == "Paused"


@pytest.mark.asyncio
async def test_handoff_dispatch_ack_and_pull_fallback() -> None:
    hass = _make_hass()

    def _reply(msg: dict) -> None:
        req_id = msg["event"]["request_id"]
        asyncio.get_running_loop().call_soon(
            resolve_mesh_pending,
            hass,
            req_id,
            {"handoffId": req_id, "targetDeviceId": "tv-1", "ok": True, "message": "Playing"},
        )

    hass.data[DATA_ACTIVE_WS_SESSIONS]["tv-1"] = (_FakeConn(on_send=_reply), 3)
    ack = await async_dispatch_handoff(
        hass, "phone-1", "tv-1", {"handoffId": "hf-1", "kind": "cinema_video", "title": "Film"}
    )
    assert ack["ok"] is True
    assert ack["handoffId"] == "hf-1"

    async_report_activity(
        hass,
        "phone-1",
        {"appId": "music_hub", "kind": "music_audio", "title": "Song", "playback": {"title": "Song", "positionMs": 9000, "isPlaying": True}},
    )
    pulled = await async_pull_handoff(hass, "tv-1", "phone-1")
    assert pulled is not None
    assert pulled["positionMs"] == 9000
    assert pulled["autoExecute"] is True


def test_clipboard_dedup_and_together_room_lifecycle() -> None:
    phone = _FakeConn()
    tv = _FakeConn()
    hass = _make_hass({"phone-1": phone, "tv-1": tv})

    for i in range(24):
        async_push_clipboard(hass, "phone-1", {"text": f"clip-{i}"})
    async_push_clipboard(hass, "phone-1", {"text": "clip-23"})
    snap = list_mesh_fleet_state(hass)
    assert len(snap["clipboard"]) == 20
    assert snap["clipboard"][0]["text"] == "clip-23"

    room = async_together_action(hass, "phone-1", "create", {"roomId": "ROOM1", "kind": "music_audio", "itemId": "t1", "positionMs": 1000})
    assert room is not None and room["participants"] == ["phone-1"]
    joined = async_together_action(hass, "tv-1", "join", {"roomId": "ROOM1"})
    assert joined is not None and joined["participants"] == ["phone-1", "tv-1"]
    after_leave = async_together_action(hass, "phone-1", "leave", {"roomId": "ROOM1"})
    assert after_leave is not None and after_leave["participants"] == ["tv-1"]
    assert async_together_action(hass, "tv-1", "leave", {"roomId": "ROOM1"}) is None
