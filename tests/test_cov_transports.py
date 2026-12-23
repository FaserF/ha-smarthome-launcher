"""Unit tests covering transport_companion, transport_hub, and mcp_tools."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from custom_components.smarthome_launcher.const import (
    DATA_COORDINATOR_MAP,
    TRANSPORT_ADB,
    TRANSPORT_COMPANION,
    TRANSPORT_REMOTE_V2,
)
from custom_components.smarthome_launcher.exceptions import (
    CannotConnect,
    CommandTimeout,
    InvalidAuth,
    PairingFailed,
)
from custom_components.smarthome_launcher.mcp_tools import build_launcher_mcp_core
from custom_components.smarthome_launcher.transport_companion import CompanionClient
from custom_components.smarthome_launcher.transport_hub import TransportHub


def _cm(
    status: int = 200,
    text: str = "{}",
    content_type: str = "application/json",
    data: bytes = b"",
) -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.content_type = content_type
    resp.text = AsyncMock(return_value=text)
    resp.read = AsyncMock(return_value=data)
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm


@pytest.mark.asyncio
async def test_companion_client_rest_and_errors() -> None:
    session = MagicMock()
    client = CompanionClient(session, "192.0.2.20", 8765, token=None, use_tls=True)
    assert client._base_url == "https://192.0.2.20:8765"
    assert client._ws_url == "wss://192.0.2.20:8765/ws"
    assert client.connected is False

    # Pair success + missing token + auth failure
    session.request = MagicMock(return_value=_cm(200, json.dumps({"token": "tok-123"})))
    assert await client.async_pair(pin=" 1234 ", secret=" sec ") == "tok-123"
    assert client.token == "tok-123"
    assert client._headers()["Authorization"] == "Bearer tok-123"

    session.request = MagicMock(return_value=_cm(200, "{}"))
    with pytest.raises(PairingFailed):
        await client.async_pair(pin="1234")

    session.request = MagicMock(return_value=_cm(401, "nope"))
    with pytest.raises(PairingFailed):
        await client.async_pair(pin="1234")

    # Standard REST endpoints
    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    assert await client.async_get_info() == {"ok": True}
    assert await client.async_provision_ha({"url": "http://ha"}) == {"ok": True}
    await client.async_deprovision_ha()
    assert await client.async_get_vitals() == {"ok": True}
    await client.async_launch_app("pkg.app")
    await client.async_uninstall_app("pkg.app")
    await client.async_stop_process("pkg.app")
    await client.async_send_key("HOME")
    await client.async_send_text("hello")
    await client.async_send_pointer({"x": 1, "y": 2})
    await client.async_check_updates()
    assert await client.async_install_update("u1", "2.0") == {"ok": True}
    assert await client.async_shell("ls") == {"ok": True}
    assert await client.async_get_settings_snapshot() == {"ok": True}
    assert await client.async_apply_settings_patch({"a": 1}) == {"ok": True}
    assert await client.async_export_backup() == {"ok": True}
    assert await client.async_restore_backup({"b": 1}) == {"ok": True}

    session.request = MagicMock(
        return_value=_cm(200, json.dumps({"apps": [{"id": "a"}]}))
    )
    assert await client.async_get_apps() == [{"id": "a"}]
    session.request = MagicMock(return_value=_cm(200, json.dumps([{"id": "b"}])))
    assert await client.async_get_apps() == [{"id": "b"}]
    assert await client.async_get_updates() == [{"id": "b"}]
    session.request = MagicMock(
        return_value=_cm(200, json.dumps({"items": [{"id": "u"}]}))
    )
    assert await client.async_get_updates() == [{"id": "u"}]

    # Screenshot paths
    session.get = MagicMock(
        return_value=_cm(200, content_type="image/png", data=b"PNG")
    )
    assert await client.async_get_screenshot() == b"PNG"
    session.get = MagicMock(return_value=_cm(404))
    assert await client.async_get_screenshot() is None
    session.get = MagicMock(return_value=_cm(403))
    with pytest.raises(InvalidAuth):
        await client.async_get_screenshot()
    session.get = MagicMock(side_effect=aiohttp.ClientError("err"))
    with pytest.raises(CannotConnect):
        await client.async_get_screenshot()

    # _request error paths
    session.request = MagicMock(return_value=_cm(404))
    assert await client.async_get_info() == {}
    session.request = MagicMock(return_value=_cm(500, "boom"))
    with pytest.raises(CannotConnect):
        await client.async_get_info()
    session.request = MagicMock(return_value=_cm(200, "not-json"))
    with pytest.raises(CannotConnect):
        await client.async_get_info()
    session.request = MagicMock(side_effect=TimeoutError())
    with pytest.raises(CommandTimeout):
        await client.async_get_info()
    session.request = MagicMock(side_effect=aiohttp.ClientError("down"))
    with pytest.raises(CannotConnect):
        await client.async_get_info()
    session.request = MagicMock(
        return_value=_cm(200, content_type="image/png", data=b"X")
    )
    assert await client._request("GET", "/img") == b"X"
    session.request = MagicMock(return_value=_cm(500, content_type="image/png"))
    with pytest.raises(CannotConnect):
        await client._request("GET", "/img")


@pytest.mark.asyncio
async def test_companion_ws_send_key_and_lifecycle() -> None:
    events: list[dict] = []
    ws = MagicMock()
    ws.closed = False
    ws.send_json = AsyncMock()
    ws.close = AsyncMock()
    session = MagicMock()
    client = CompanionClient(session, "192.0.2.20", token="t", on_event=events.append)
    client._ws = ws
    client._connected = True
    await client.async_send_key("BACK")
    ws.send_json.assert_awaited_once_with({"type": "key", "key": "BACK"})
    await client.async_stop_ws()
    ws.close.assert_awaited_once()

    no_tok = CompanionClient(session, "192.0.2.20", token=None)
    await no_tok.async_start_ws()
    assert no_tok._ws_task is None


@pytest.mark.asyncio
async def test_transport_hub_routing_and_fallbacks() -> None:
    comp = MagicMock()
    comp.token = "tok"
    comp.connected = True
    comp.async_start_ws = AsyncMock()
    comp.async_stop_ws = AsyncMock()
    comp.async_send_key = AsyncMock()
    comp.async_launch_app = AsyncMock()
    comp.async_shell = AsyncMock(return_value={"output": "ok"})
    comp.async_get_screenshot = AsyncMock(return_value=b"IMG")
    comp.async_send_text = AsyncMock()
    comp.async_get_info = AsyncMock(return_value={"name": "TV"})
    comp.async_get_vitals = AsyncMock(return_value={"cpu": 1})

    remote = MagicMock()
    remote.connected = True
    remote.async_connect = AsyncMock()
    remote.async_disconnect = AsyncMock()
    remote.async_send_key = AsyncMock()
    remote.async_launch_app = AsyncMock()
    remote.get_snapshot = MagicMock(return_value={"state": "on"})

    adb = MagicMock()
    adb.connected = True
    adb.async_connect = AsyncMock(return_value=True)
    adb.async_disconnect = AsyncMock()
    adb.async_send_key = AsyncMock()
    adb.async_launch_app = AsyncMock()
    adb.async_shell = AsyncMock(return_value="adb-ok")
    adb.async_screencap = AsyncMock(return_value=b"ADBIMG")

    hub = TransportHub(companion=comp, remote_v2=remote, adb=adb)
    assert hub.active_transport == TRANSPORT_COMPANION
    await hub.async_start()
    comp.async_start_ws.assert_awaited_once()
    adb.async_connect.assert_not_awaited()

    assert await hub.async_send_key("home") == TRANSPORT_COMPANION
    assert await hub.async_launch_app("pkg") == TRANSPORT_COMPANION
    assert await hub.async_shell("id") == "ok"
    assert await hub.async_screenshot() == b"IMG"
    assert await hub.async_screenshot() == b"IMG"  # cached
    await hub.async_send_text("hi")
    snap = await hub.async_get_status_snapshot()
    assert snap["transport"] == TRANSPORT_COMPANION

    # Fallback to Remote v2
    comp.async_send_key = AsyncMock(side_effect=CannotConnect("down"))
    comp.async_launch_app = AsyncMock(side_effect=CannotConnect("down"))
    comp.async_get_info = AsyncMock(side_effect=CannotConnect("down"))
    comp.connected = False
    assert hub.active_transport == TRANSPORT_REMOTE_V2
    assert await hub.async_send_key("home") == TRANSPORT_REMOTE_V2
    assert await hub.async_launch_app("pkg") == TRANSPORT_REMOTE_V2
    assert (await hub.async_get_status_snapshot())["transport"] == TRANSPORT_REMOTE_V2

    # Fallback to ADB
    remote.connected = False
    comp.async_shell = AsyncMock(side_effect=CannotConnect("down"))
    comp.async_get_screenshot = AsyncMock(side_effect=CannotConnect("down"))
    comp.async_send_text = AsyncMock(side_effect=CannotConnect("down"))
    hub._last_screenshot = None
    assert hub.active_transport == TRANSPORT_ADB
    assert await hub.async_send_key("home") == TRANSPORT_ADB
    assert await hub.async_launch_app("pkg") == TRANSPORT_ADB
    assert await hub.async_shell("id") == "adb-ok"
    assert await hub.async_screenshot() == b"ADBIMG"
    await hub.async_send_text("a b")
    assert (await hub.async_get_status_snapshot())["transport"] == TRANSPORT_ADB
    await hub.async_stop()

    empty_hub = TransportHub()
    assert empty_hub.active_transport is None
    with pytest.raises(CannotConnect):
        await empty_hub.async_send_key("HOME")
    with pytest.raises(CannotConnect):
        await empty_hub.async_launch_app("pkg")
    with pytest.raises(CannotConnect):
        await empty_hub.async_shell("id")
    with pytest.raises(CannotConnect):
        await empty_hub.async_send_text("x")
    with pytest.raises(CannotConnect):
        await empty_hub.async_get_status_snapshot()


@pytest.mark.asyncio
async def test_mcp_tools_all_handlers() -> None:
    hass = MagicMock()
    hass.services.async_call = AsyncMock(return_value={"stdout": "ok"})
    coord = MagicMock()
    coord.last_update_success = True
    coord.data = {"online": True, "foreground_app": "pkg.tv"}
    coord.config_entry.entry_id = "e1"
    coord.config_entry.title = "Living TV"
    coord.config_entry.data = {
        "device_id": "d1",
        "device_name": "Living TV",
        "device_class": "android_tv",
    }
    coord.config_entry.options = {"allow_privileged_actions": True}
    coord.config_entry.runtime_data.hub.async_send_key = AsyncMock()
    coord.config_entry.runtime_data.ambilight.async_restore_lights = AsyncMock()
    hass.data = {DATA_COORDINATOR_MAP: {"e1": coord}}

    core = build_launcher_mcp_core(hass)

    async def _invoke(name: str, args: dict) -> dict:
        rpc = await core._call_tool(
            1, {"name": name, "arguments": args}, read_only=False
        )
        return json.loads(rpc["result"]["content"][0]["text"])

    res_list = await _invoke("launcher_list_devices", {"device": "living"})
    assert res_list["count"] == 1
    assert (await _invoke("launcher_launch_app", {"package": "p"}))["ok"]
    assert (await _invoke("launcher_stop_app", {"package": "p"}))["ok"]
    assert (await _invoke("launcher_send_remote_key", {"key": "HOME"}))["ok"]
    assert (await _invoke("launcher_media_control", {"action": "play"}))["ok"]
    assert (
        await _invoke(
            "launcher_send_notification",
            {"title": "Hi", "message": "Body", "timeout": 5},
        )
    )["ok"]
    assert (
        await _invoke(
            "launcher_open_camera",
            {"camera_entity_id": "camera.door", "title": "Door"},
        )
    )["ok"]
    with patch(
        "custom_components.smarthome_launcher.briefing.build_briefing_context",
        return_value={"summary": "ok"},
    ):
        assert (await _invoke("launcher_trigger_briefing", {}))["ok"]
    assert (await _invoke("launcher_ambilight_control", {"enabled": False}))["ok"]
    coord.config_entry.runtime_data.ambilight.async_restore_lights.assert_awaited_once()
    assert (await _invoke("launcher_set_tweak", {"key": "k", "value": "v"}))["ok"]
    assert (await _invoke("launcher_adb_command", {"command": "id"}))["ok"]

    # device_not_found branches
    assert (
        await _invoke("launcher_send_remote_key", {"device": "missing", "key": "HOME"})
    )["ok"] is False
    assert (
        await _invoke("launcher_media_control", {"device": "missing", "action": "play"})
    )["ok"] is False
    assert (await _invoke("launcher_trigger_briefing", {"device": "missing"}))[
        "ok"
    ] is False
    assert (
        await _invoke(
            "launcher_ambilight_control", {"device": "missing", "enabled": True}
        )
    )["ok"] is False
