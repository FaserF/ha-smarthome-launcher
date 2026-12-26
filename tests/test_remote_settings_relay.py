"""Tests for the live cross-device remote settings relay."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.smarthome_launcher.const import (
    DATA_ACTIVE_WS_SESSIONS,
    DATA_COORDINATOR_MAP,
)
from custom_components.smarthome_launcher.remote_settings_relay import (
    async_broadcast_settings_push,
    async_fetch_remote_settings_schema,
    async_mutate_remote_setting,
    list_fleet_devices,
    register_ui_subscriber,
    resolve_pending_response,
)


def _make_hass(coords: dict, ws_sessions: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        data={
            DATA_COORDINATOR_MAP: coords,
            DATA_ACTIVE_WS_SESSIONS: ws_sessions if ws_sessions is not None else {},
        }
    )


def _make_coord(
    device_id: str,
    name: str,
    device_class: str,
    *,
    online: bool = True,
    host: str = "",
    companion: object | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        data=SimpleNamespace(
            device_id=device_id,
            device_name=name,
            device_class=device_class,
            online=online,
            active_transport="ha_ws" if online else "",
            launcher_version="1.0.0",
        ),
        config_entry=SimpleNamespace(
            entry_id=f"entry-{device_id}",
            data={"device_id": device_id, "host": host, "port": 8765},
            runtime_data=SimpleNamespace(companion=companion) if companion else None,
        ),
    )


def test_list_fleet_devices_maps_platforms_and_online() -> None:
    hass = _make_hass(
        {
            "e1": _make_coord("tv-1", "Living TV", "android_tv", online=True, host="192.0.2.10"),
            "e2": _make_coord("pc-1", "Notebook", "windows", online=False),
        }
    )
    devices = list_fleet_devices(hass)
    assert len(devices) == 2
    by_id = {d["deviceId"]: d for d in devices}
    assert by_id["tv-1"]["platform"] == "android_tv"
    assert by_id["tv-1"]["online"] is True
    assert by_id["tv-1"]["companionUrl"] == "http://192.0.2.10:8765"
    assert by_id["pc-1"]["platform"] == "windows_desktop"
    assert by_id["pc-1"]["online"] is False


@pytest.mark.asyncio
async def test_fetch_schema_over_ws_roundtrip() -> None:
    sample_schema = {
        "schemaVersion": 1,
        "deviceId": "tv-1",
        "deviceName": "Living TV",
        "platform": "android_tv",
        "revision": 3,
        "updatedAtEpochMs": 1700000000000,
        "sections": [],
    }
    sent: list[dict] = []

    class FakeConn:
        def send_message(self, frame: dict) -> None:
            sent.append(frame)
            req_id = frame["event"]["request_id"]
            asyncio.get_running_loop().call_soon(
                resolve_pending_response, hass, req_id, {"schema": sample_schema}
            )

    hass = _make_hass(
        {"e1": _make_coord("tv-1", "Living TV", "android_tv", online=True)},
        ws_sessions={"tv-1": (FakeConn(), 7)},
    )
    schema = await async_fetch_remote_settings_schema(hass, "tv-1", timeout=2.0)
    assert schema["deviceId"] == "tv-1"
    assert schema["transport"] == "ha_ws"
    assert sent[0]["event"]["command"] == "settings_schema_get"


@pytest.mark.asyncio
async def test_fetch_schema_falls_back_to_companion_http() -> None:
    companion = MagicMock()
    companion.async_get_settings_schema = AsyncMock(
        return_value={
            "ok": True,
            "schema": {
                "schemaVersion": 1,
                "deviceId": "pc-1",
                "deviceName": "Notebook",
                "platform": "windows_desktop",
                "revision": 2,
                "updatedAtEpochMs": 1700000000000,
                "sections": [],
            },
        }
    )
    hass = _make_hass(
        {"e1": _make_coord("pc-1", "Notebook", "windows", online=True, companion=companion)}
    )
    schema = await async_fetch_remote_settings_schema(hass, "pc-1", timeout=1.0)
    assert schema["transport"] == "companion_direct"
    companion.async_get_settings_schema.assert_awaited_once()


@pytest.mark.asyncio
async def test_mutate_broadcasts_to_siblings_and_ui_subscribers() -> None:
    sibling_msgs: list[dict] = []
    ui_msgs: list[dict] = []

    class TvConn:
        def send_message(self, frame: dict) -> None:
            req_id = frame["event"]["request_id"]
            asyncio.get_running_loop().call_soon(
                resolve_pending_response,
                hass,
                req_id,
                {
                    "ok": True,
                    "requestId": req_id,
                    "targetDeviceId": "tv-1",
                    "entryId": "mute",
                    "revision": 5,
                    "updatedEntry": {"id": "mute", "kind": "toggle", "title": "Mute", "checked": True},
                },
            )

    class SiblingConn:
        def send_message(self, frame: dict) -> None:
            sibling_msgs.append(frame)

    class UiConn:
        def send_message(self, frame: dict) -> None:
            ui_msgs.append(frame)

    hass = _make_hass(
        {"e1": _make_coord("tv-1", "TV", "android_tv"), "e2": _make_coord("ph-1", "Phone", "android_phone")},
        ws_sessions={"tv-1": (TvConn(), 1), "ph-1": (SiblingConn(), 2)},
    )
    cleanup = register_ui_subscriber(hass, UiConn(), 99)
    res = await async_mutate_remote_setting(
        hass,
        "tv-1",
        {"requestId": "req-1", "entryId": "mute", "kind": "toggle", "boolValue": True},
    )
    assert res["ok"] is True
    assert len(sibling_msgs) == 1
    assert sibling_msgs[0]["event"]["event"] == "settings_schema_updated"
    assert len(ui_msgs) == 1
    assert ui_msgs[0]["event"]["revision"] == 5
    cleanup()
    assert async_broadcast_settings_push(hass, "tv-1", {"revision": 6}) == 1


@pytest.mark.asyncio
async def test_offline_device_returns_error() -> None:
    hass = _make_hass({"e1": _make_coord("pc-off", "Offline PC", "windows", online=False)})
    with pytest.raises(RuntimeError, match="offline or unreachable"):
        await async_fetch_remote_settings_schema(hass, "pc-off", timeout=0.2)
    res = await async_mutate_remote_setting(hass, "pc-off", {"entryId": "mute", "kind": "toggle"})
    assert res["ok"] is False
    assert "offline" in res["error"]
