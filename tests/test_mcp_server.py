"""Unit tests for the opt-in Smart Home Launcher MCP server (/api/smarthome_launcher/mcp)."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.smarthome_launcher.const import (
    CONF_MCP_API_TOKEN,
    CONF_MCP_ENABLED,
    CONF_MCP_READ_ONLY,
    DATA_COORDINATOR_MAP,
    DOMAIN,
)
from custom_components.smarthome_launcher.mcp_server import _resolve_mcp_config
from custom_components.smarthome_launcher.mcp_tools import build_launcher_mcp_core


def _fake_hass() -> SimpleNamespace:
    hub = SimpleNamespace(async_send_key=AsyncMock())
    amb = SimpleNamespace(async_restore_lights=AsyncMock())
    entry = SimpleNamespace(
        entry_id="tv1",
        title="Living Room TV",
        data={
            "device_id": "tv1",
            "device_name": "Living Room TV",
            "device_class": "android_tv",
            CONF_MCP_ENABLED: True,
            CONF_MCP_API_TOKEN: "launcher-tok",
            CONF_MCP_READ_ONLY: False,
        },
        options={"allow_privileged_actions": False},
        runtime_data=SimpleNamespace(hub=hub, ambilight=amb),
    )
    coord = SimpleNamespace(
        config_entry=entry,
        last_update_success=True,
        data={
            "online": True,
            "screen_on": True,
            "foreground_app": "com.example.tv",
            "active_transport": "companion",
        },
    )
    return SimpleNamespace(
        data={DATA_COORDINATOR_MAP: {"tv1": coord}},
        config_entries=SimpleNamespace(async_entries=lambda _d: [entry]),
        services=SimpleNamespace(async_call=AsyncMock(return_value={"output": "ok"})),
        states=SimpleNamespace(get=lambda _e: None),
    )


@pytest.mark.asyncio
async def test_launcher_mcp_tools_and_readonly() -> None:
    hass = _fake_hass()
    cfg = _resolve_mcp_config(hass)  # type: ignore[arg-type]
    assert cfg.enabled is True
    assert cfg.api_token == "launcher-tok"

    core = build_launcher_mcp_core(hass)  # type: ignore[arg-type]
    listed = await core.handle_jsonrpc(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    names = {t["name"] for t in listed["result"]["tools"]}  # type: ignore[index]
    assert {
        "launcher_list_devices",
        "launcher_launch_app",
        "launcher_send_remote_key",
        "launcher_adb_command",
    } <= names

    devs = await core.handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "launcher_list_devices"},
        }
    )
    data = json.loads(devs["result"]["content"][0]["text"])  # type: ignore[index]
    assert data["count"] == 1
    assert data["devices"][0]["name"] == "Living Room TV"

    ro_block = await core.handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "launcher_launch_app",
                "arguments": {"package": "foo.bar"},
            },
        },
        read_only=True,
    )
    assert ro_block["result"]["isError"] is True  # type: ignore[index]
    assert DOMAIN == "smarthome_launcher"


def test_mcp_core_fallback_and_v10_1_1_pin(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression for issue #2: fallback when faserf_ha_templates.mcp_core is missing and v10.1.1 pin."""
    root = Path(__file__).resolve().parent.parent
    manifest_text = (
        root / "custom_components" / "smarthome_launcher" / "manifest.json"
    ).read_text(encoding="utf-8")
    req_text = (root / "requirements_test.txt").read_text(encoding="utf-8")
    expected_whl = "https://github.com/FaserF/repo-template/releases/download/v10.1.1/faserf_ha_templates-10.1.1-py3-none-any.whl"
    assert "faserf_ha_templates-10.1.1-py3-none-any.whl" in manifest_text
    assert "faserf_ha_templates-10.1.1-py3-none-any.whl" in req_text
    assert expected_whl in manifest_text
    assert expected_whl in req_text

    import custom_components.smarthome_launcher.config_flow as config_flow_mod
    import custom_components.smarthome_launcher.mcp_server as mcp_server_mod
    import custom_components.smarthome_launcher.mcp_tools as mcp_tools_mod

    monkeypatch.setitem(sys.modules, "faserf_ha_templates.mcp_core", None)
    monkeypatch.setitem(sys.modules, "faserf_ha_templates.mcp_server_base", None)
    reloaded_tools = importlib.reload(mcp_tools_mod)
    reloaded_server = importlib.reload(mcp_server_mod)
    reloaded_flow = importlib.reload(config_flow_mod)

    assert reloaded_tools.McpServerCore is not None
    assert reloaded_server.HaMcpConfig is not None
    assert reloaded_flow.SmartHomeLauncherConfigFlow is not None

    monkeypatch.undo()
    importlib.reload(mcp_tools_mod)
    importlib.reload(mcp_server_mod)
    importlib.reload(config_flow_mod)
