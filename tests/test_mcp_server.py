"""Unit tests for the opt-in Smart Home Launcher MCP server (/api/smarthome_launcher/mcp)."""

from __future__ import annotations

import json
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
