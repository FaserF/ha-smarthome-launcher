"""Tests for Windows Desktop Companion v2 remote control support."""

from __future__ import annotations

import base64
import json
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant

from custom_components.smarthome_launcher.binary_sensor import (
    async_setup_entry as setup_binary_sensors,
)
from custom_components.smarthome_launcher.button import (
    async_setup_entry as setup_buttons,
)
from custom_components.smarthome_launcher.camera import (
    WindowsDesktopScreenCamera,
)
from custom_components.smarthome_launcher.camera import (
    async_setup_entry as setup_cameras,
)
from custom_components.smarthome_launcher.const import (
    DATA_COORDINATOR_MAP,
    DOMAIN,
)
from custom_components.smarthome_launcher.exceptions import (
    CannotConnect,
    InvalidAuth,
    PrivilegedActionDisabled,
)
from custom_components.smarthome_launcher.mcp_tools import build_launcher_mcp_core
from custom_components.smarthome_launcher.models import DeviceVitals, LauncherState
from custom_components.smarthome_launcher.notify import SmartHomeLauncherNotifyEntity
from custom_components.smarthome_launcher.remote import SmartHomeLauncherRemote
from custom_components.smarthome_launcher.sensor import (
    async_setup_entry as setup_sensors,
)
from custom_components.smarthome_launcher.services import async_register_services
from custom_components.smarthome_launcher.switch import (
    RemoteAgentSwitchEntity,
    RemoteKillSwitchEntity,
    WindowsMasterMuteSwitchEntity,
)
from custom_components.smarthome_launcher.switch import (
    async_setup_entry as setup_switches,
)
from custom_components.smarthome_launcher.transport_companion import CompanionClient


def _cm(status: int, body: str = "", content_type: str = "application/json", data: bytes = b"") -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.content_type = content_type
    resp.text = AsyncMock(return_value=body)
    resp.read = AsyncMock(return_value=data or body.encode("utf-8"))
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm


def _make_coord(
    *,
    device_class: str = "windows_desktop",
    capabilities: list[str] | None = None,
    companion: Any = None,
) -> Any:
    state = LauncherState(
        online=True,
        device_id="win-1",
        device_name="Workstation",
        device_class=device_class,
        capabilities=list(capabilities or []),
        vitals=DeviceVitals(cpu_percent=12.0, ram_percent=42.5, screen_on=True),
    )
    hub = MagicMock()
    hub.companion = companion
    hub.async_send_key = AsyncMock(return_value="companion")
    hub.async_launch_app = AsyncMock(return_value="companion")
    entry = SimpleNamespace(
        entry_id="entry-win-1",
        title="Workstation",
        data={"device_id": "win-1", "device_name": "Workstation", "device_class": device_class},
        options={"allow_privileged_actions": True},
        runtime_data=SimpleNamespace(coordinator=None, hub=hub, ambilight=None, media_hub_coordinator=None),
    )
    coord = SimpleNamespace(
        config_entry=entry,
        data=state,
        hub=hub,
        last_update_success=True,
        async_set_updated_data=MagicMock(),
        async_request_refresh=AsyncMock(),
    )
    entry.runtime_data.coordinator = coord
    return coord


async def test_companion_v2_transport_methods() -> None:
    """Exercise all Companion v2 REST methods and payload extraction."""
    session = MagicMock()
    client = CompanionClient(session, "127.0.0.1", token="tok")

    b64 = base64.b64encode(b"\x89PNG-FRAME").decode("ascii")
    session.request = MagicMock(
        return_value=_cm(200, json.dumps({"channel": "screenshot", "ok": True, "payload": {"format": "png", "dataBase64": b64}}))
    )
    assert await client.fetch_remote_screenshot() == b"\x89PNG-FRAME"

    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    await client.send_remote_input("click", {"x": 10, "y": 20}, telegram_approved=True)
    _, kwargs = session.request.call_args[0], session.request.call_args.kwargs
    assert kwargs["json"]["kind"] == "click"
    assert kwargs["json"]["telegram_approved"] is True
    assert kwargs["headers"]["X-Telegram-Approved"] == "true"

    session.request = MagicMock(return_value=_cm(200, json.dumps({"channel": "windows", "ok": True, "payload": [{"id": "w1", "title": "Code"}]})))
    assert await client.list_windows() == [{"id": "w1", "title": "Code"}]

    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    assert (await client.window_action("move", "w1", 0, 0, 800, 600))["ok"] is True

    session.request = MagicMock(return_value=_cm(200, json.dumps({"channel": "processes", "ok": True, "payload": [{"pid": 123, "command": "app"}]})))
    assert await client.list_processes() == [{"pid": 123, "command": "app"}]

    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    assert (await client.kill_process(123, force=True, telegram_approved=True))["ok"] is True
    assert session.request.call_args[0][0] == "DELETE"

    assert (await client.file_list("C:/tmp"))["ok"] is True
    assert (await client.file_read("C:/tmp/a.txt"))["ok"] is True
    assert (await client.file_write("C:/tmp/a.txt", "hello", overwrite=True, telegram_approved=True))["ok"] is True
    assert (await client.file_delete("C:/tmp/a.txt", telegram_approved=True))["ok"] is True

    session.request = MagicMock(return_value=_cm(200, json.dumps({"stdout": "ok", "exitCode": 0})))
    res = await client.run_shell("Get-Date", shell="powershell", timeout_seconds=15, telegram_approved=True)
    assert res["stdout"] == "ok"
    assert session.request.call_args.kwargs["json"]["timeoutSeconds"] == 15

    session.request = MagicMock(return_value=_cm(200, json.dumps({"text": "clip"})))
    assert (await client.get_clipboard())["text"] == "clip"
    assert (await client.set_clipboard("hi"))["text"] == "clip"

    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    assert (await client.send_notification("Alert", "Body"))["ok"] is True
    assert (await client.system_action("lock", {"now": True}, telegram_approved=True))["ok"] is True
    assert (await client.fetch_policy())["ok"] is True
    assert (await client.update_policy({"enabled": False}))["ok"] is True

    session.request = MagicMock(return_value=_cm(200, json.dumps({"channel": "audit", "ok": True, "payload": [{"action": "lock", "allowed": True}]})))
    assert len(await client.fetch_audit_log()) == 1

    session.request = MagicMock(return_value=_cm(200, json.dumps({"apps": [{"id": "notepad"}]})))
    assert await client.list_apps() == [{"id": "notepad"}]
    session.request = MagicMock(return_value=_cm(200, json.dumps({"ok": True})))
    assert (await client.launch_app("notepad.exe"))["ok"] is True


@pytest.mark.parametrize(
    ("body", "exc_cls", "needle"),
    [
        (json.dumps({"ok": False, "telegram_approval_required": True, "status": "TELEGRAM_APPROVAL_REQUIRED"}), PrivilegedActionDisabled, "TELEGRAM_APPROVAL_REQUIRED"),
        (json.dumps({"ok": False, "error": "kill_switch_active"}), PrivilegedActionDisabled, "kill_switch_active"),
        (json.dumps({"ok": False, "error": "policy_denied:approval_required"}), PrivilegedActionDisabled, "approval_required"),
        ("Forbidden", InvalidAuth, "rejected"),
    ],
)
async def test_companion_403_surface_tier2_errors(body: str, exc_cls: type[Exception], needle: str) -> None:
    """Verify 403 Tier 2 policy/kill-switch errors surface cleanly without breaking auth 403."""
    session = MagicMock()
    session.request = MagicMock(return_value=_cm(403, body))
    client = CompanionClient(session, "127.0.0.1", token="tok")
    with pytest.raises(exc_cls, match=needle):
        await client.run_shell("whoami")


async def test_capability_gating_and_entities(hass: HomeAssistant) -> None:
    """Android-only devices stay uncluttered; Windows remote devices gain v2 entities."""
    android_coord = _make_coord(device_class="android_tv", capabilities=["remote"])
    win_comp = MagicMock()
    win_comp.fetch_remote_screenshot = AsyncMock(return_value=b"PNG-DATA")
    win_comp.update_policy = AsyncMock(return_value={"ok": True})
    win_comp.system_action = AsyncMock(return_value={"ok": True})
    win_comp.send_remote_input = AsyncMock(return_value={"ok": True})
    win_comp.send_notification = AsyncMock(return_value={"ok": True})
    win_coord = _make_coord(device_class="windows_desktop", capabilities=["remote_agent"], companion=win_comp)

    async def _collect(setup_fn: Any, coord: Any) -> list[Any]:
        added: list[Any] = []
        await setup_fn(hass, coord.config_entry, added.extend)
        return added

    assert not any(isinstance(e, WindowsDesktopScreenCamera) for e in await _collect(setup_cameras, android_coord))
    assert len(await _collect(setup_sensors, win_coord)) == len(await _collect(setup_sensors, android_coord)) + 4
    assert len(await _collect(setup_binary_sensors, win_coord)) == len(await _collect(setup_binary_sensors, android_coord)) + 4
    assert len(await _collect(setup_switches, win_coord)) == len(await _collect(setup_switches, android_coord)) + 3
    assert len(await _collect(setup_buttons, win_coord)) == len(await _collect(setup_buttons, android_coord)) + 4

    # Camera fetch + graceful fallback
    cam = WindowsDesktopScreenCamera(win_coord)
    assert await cam.async_camera_image() == b"PNG-DATA"
    win_comp.fetch_remote_screenshot = AsyncMock(side_effect=CannotConnect("offline"))
    assert await cam.async_camera_image() is None

    # Switches
    agent_sw = RemoteAgentSwitchEntity(win_coord)
    agent_sw.async_write_ha_state = MagicMock()
    await agent_sw.async_turn_off()
    assert agent_sw.is_on is False
    win_comp.update_policy.assert_awaited_with({"enabled": False})

    kill_sw = RemoteKillSwitchEntity(win_coord)
    kill_sw.async_write_ha_state = MagicMock()
    await kill_sw.async_turn_on()
    assert kill_sw.is_on is True
    await kill_sw.async_turn_off()
    assert kill_sw.is_on is False

    mute_sw = WindowsMasterMuteSwitchEntity(win_coord)
    await mute_sw.async_turn_on()
    assert mute_sw.is_on is True
    win_comp.system_action.assert_awaited_with("mute", {"value": True})

    # Remote input forwarding
    remote = SmartHomeLauncherRemote(win_coord)
    await remote.async_send_command(["click:50,60", "shortcut:CTRL+C", "HOME"])
    assert win_comp.send_remote_input.await_count == 2
    win_coord.hub.async_send_key.assert_awaited_with("HOME")

    # Notify forwarding to Windows Toast
    notifier = SmartHomeLauncherNotifyEntity(win_coord)
    notifier.hass = hass
    await notifier.async_send_message("Build complete", title="CI")
    win_comp.send_notification.assert_awaited_once_with("CI", "Build complete")


async def test_windows_services_and_mcp_tools(hass: HomeAssistant) -> None:
    """Verify all Windows v2 services dispatch and all 7 MCP tools register/run."""
    comp = MagicMock()
    comp.run_shell = AsyncMock(return_value={"stdout": "hi", "exitCode": 0})
    comp.list_windows = AsyncMock(return_value=[{"id": "w1", "title": "Term"}])
    comp.window_action = AsyncMock(return_value={"ok": True})
    comp.list_processes = AsyncMock(return_value=[{"pid": 1}])
    comp.kill_process = AsyncMock(return_value={"ok": True})
    comp.file_list = AsyncMock(return_value={"entries": []})
    comp.file_read = AsyncMock(return_value={"content": "abc"})
    comp.file_write = AsyncMock(return_value={"ok": True})
    comp.file_delete = AsyncMock(return_value={"ok": True})
    comp.send_remote_input = AsyncMock(return_value={"ok": True})
    comp.set_clipboard = AsyncMock(return_value={"ok": True})
    comp.launch_app = AsyncMock(return_value={"ok": True})
    comp.fetch_remote_screenshot = AsyncMock(return_value=b"IMG")
    comp.send_notification = AsyncMock(return_value={"ok": True})
    comp.system_action = AsyncMock(return_value={"ok": True})

    coord = _make_coord(device_class="windows_desktop", capabilities=["remote_agent", "mcp"], companion=comp)
    hass.data[DATA_COORDINATOR_MAP] = {"entry-win-1": coord}
    async_register_services(hass)

    assert await hass.services.async_call(DOMAIN, "run_powershell", {"command": "dir", "telegram_approved": True}, blocking=True, return_response=True) == {"stdout": "hi", "exitCode": 0}
    assert await hass.services.async_call(DOMAIN, "run_shell", {"command": "ls", "shell": "shell"}, blocking=True, return_response=True) == {"stdout": "hi", "exitCode": 0}
    assert await hass.services.async_call(DOMAIN, "window_action", {"action": "list"}, blocking=True, return_response=True) == {"windows": [{"id": "w1", "title": "Term"}]}
    assert await hass.services.async_call(DOMAIN, "window_action", {"action": "focus", "target": "w1"}, blocking=True, return_response=True) == {"ok": True}
    assert await hass.services.async_call(DOMAIN, "process_action", {"action": "list"}, blocking=True, return_response=True) == {"processes": [{"pid": 1}]}
    assert await hass.services.async_call(DOMAIN, "process_action", {"action": "kill", "pid": 1, "force": True, "telegram_approved": True}, blocking=True, return_response=True) == {"ok": True}
    assert await hass.services.async_call(DOMAIN, "file_list", {"path": "C:/"}, blocking=True, return_response=True) == {"entries": []}
    assert await hass.services.async_call(DOMAIN, "file_read", {"path": "C:/a"}, blocking=True, return_response=True) == {"content": "abc"}
    assert await hass.services.async_call(DOMAIN, "file_write", {"path": "C:/a", "content": "x", "telegram_approved": True}, blocking=True, return_response=True) == {"ok": True}
    await hass.services.async_call(DOMAIN, "send_input", {"action": "type", "params": {"text": "ok"}}, blocking=True)
    await hass.services.async_call(DOMAIN, "set_clipboard", {"text": "copied"}, blocking=True)
    await hass.services.async_call(DOMAIN, "launch_app", {"target": "calc.exe"}, blocking=True)
    comp.launch_app.assert_awaited_once_with("calc.exe")

    core = build_launcher_mcp_core(hass)
    listed = await core.handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = {t["name"] for t in listed["result"]["tools"]}
    expected = {
        "windows_powershell",
        "windows_screenshot",
        "windows_input",
        "windows_window_action",
        "windows_file_op",
        "windows_notify",
        "windows_system_action",
    }
    assert expected.issubset(names)

    for idx, (tool, args) in enumerate(
        [
            ("windows_powershell", {"command": "echo hi"}),
            ("windows_screenshot", {}),
            ("windows_input", {"action": "click", "params": {"x": 1, "y": 2}}),
            ("windows_window_action", {"action": "list"}),
            ("windows_file_op", {"op": "read", "path": "C:/a"}),
            ("windows_notify", {"title": "Hi", "message": "There"}),
            ("windows_system_action", {"action": "lock"}),
        ],
        start=2,
    ):
        resp = await core.handle_jsonrpc(
            {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tool, "arguments": args}}
        )
        assert not resp["result"].get("isError"), f"{tool} failed: {resp}"
