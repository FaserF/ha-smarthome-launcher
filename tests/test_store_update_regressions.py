"""Regression tests for Store, Update, Companion, Coordinator, Repairs & MCP fixes."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    DATA_COORDINATOR_MAP,
    DOMAIN,
)
from custom_components.smarthome_launcher.mcp_tools import build_launcher_mcp_core
from custom_components.smarthome_launcher.media_hub_coordinator import (
    MediaHubCoordinator,
)
from custom_components.smarthome_launcher.models import LauncherState
from custom_components.smarthome_launcher.repairs import async_create_fix_flow
from custom_components.smarthome_launcher.switch import PrivateDnsSwitchEntity
from custom_components.smarthome_launcher.transport_companion import CompanionClient
from custom_components.smarthome_launcher.update import MediaHubExtensionUpdateEntity


@pytest.mark.asyncio
async def test_mcp_list_devices_handles_real_launcher_state() -> None:
    from custom_components.smarthome_launcher.models import DeviceVitals, MediaState

    state = LauncherState(
        online=True,
        foreground_app="de.fabiseitz.launcher",
        active_transport="companion",
        vitals=DeviceVitals(screen_on=True),
        media=MediaState(state="idle"),
    )
    entry = SimpleNamespace(
        entry_id="tv1",
        title="Living Room TV",
        data={
            "device_id": "tv1",
            "device_name": "Living Room TV",
            "device_class": "android_tv",
        },
        options={"allow_privileged_actions": False},
        runtime_data=SimpleNamespace(hub=SimpleNamespace(), ambilight=None),
    )
    coord = SimpleNamespace(config_entry=entry, last_update_success=True, data=state)
    hass = SimpleNamespace(
        data={DATA_COORDINATOR_MAP: {"tv1": coord}},
        config_entries=SimpleNamespace(async_entries=lambda _d: [entry]),
        services=SimpleNamespace(async_call=AsyncMock()),
        states=SimpleNamespace(get=lambda _e: None),
    )
    core = build_launcher_mcp_core(hass)  # type: ignore[arg-type]
    resp = await core.handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "launcher_list_devices", "arguments": {}},
        }
    )
    assert resp["result"]["isError"] is False  # type: ignore[index]


@pytest.mark.asyncio
async def test_companion_debloat_and_update_all() -> None:
    client = CompanionClient(
        session=MagicMock(), host="127.0.0.1", port=8099, token="tok"
    )
    client._request = AsyncMock(return_value={"ok": True})  # type: ignore[method-assign]

    await client.async_debloat_package("com.example.bloat")
    client._request.assert_called_with(
        "POST",
        "/api/v1/debloat/apply",
        json_body={"packages": ["com.example.bloat"]},
    )

    await client.async_update_all()
    client._request.assert_called_with(
        "POST", "/api/v1/updates/install", json_body={"id": "all"}, timeout=60
    )


@pytest.mark.asyncio
async def test_private_dns_switch_uses_hostname_and_off() -> None:
    companion = SimpleNamespace(async_set_tweak=AsyncMock())
    hub = SimpleNamespace(companion=companion)
    state = LauncherState(online=True, private_dns_enabled=False)
    coord = SimpleNamespace(
        config_entry=SimpleNamespace(
            entry_id="e1",
            title="TV",
            data={"device_id": "d1"},
            options={"private_dns_hostname": "dns.adguard-dns.com"},
        ),
        data=state,
        hub=hub,
        async_set_updated_data=MagicMock(),
    )
    sw = PrivateDnsSwitchEntity(coord)
    await sw.async_turn_on()
    companion.async_set_tweak.assert_called_with("private_dns", "dns.adguard-dns.com")
    assert state.private_dns_enabled is True
    await sw.async_turn_off()
    companion.async_set_tweak.assert_called_with("private_dns", "off")
    assert state.private_dns_enabled is False


def test_media_hub_extension_update_entity_properties() -> None:
    entry = SimpleNamespace(entry_id="mh1", title="Media Hub")
    coord = SimpleNamespace(
        config_entry=entry,
        data={
            "extensions": {
                "extensions": [
                    {
                        "id": "ytmusic",
                        "name": "YouTube Music",
                        "version": "1.0.0",
                        "pending_update": {"version": "1.2.0", "changelog": "Fixes"},
                    }
                ]
            }
        },
        async_request_refresh=AsyncMock(),
    )
    ent = MediaHubExtensionUpdateEntity(coord, "ytmusic")
    assert ent.installed_version == "1.0.0"
    assert ent.latest_version == "1.2.0"


@pytest.mark.asyncio
async def test_repairs_restart_required_returns_custom_flow(
    hass: HomeAssistant,
) -> None:
    flow = await async_create_fix_flow(hass, "restart_required_0.1.2", None)
    assert type(flow).__name__ == "_RestartRequiredRepairFlow"


@pytest.mark.asyncio
async def test_media_hub_coordinator_handles_state_snapshot(
    hass: HomeAssistant,
) -> None:
    import asyncio

    import aiohttp

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Media Hub",
        unique_id="mh-snap-1",
        data={CONF_DEVICE_ID: "mh-snap-1", CONF_DEVICE_NAME: "Media Hub"},
    )
    entry.add_to_hass(hass)

    class _FakeMsg:
        type = aiohttp.WSMsgType.TEXT

        def json(self):
            return {
                "type": "state_snapshot",
                "playback": {"state": "playing"},
                "dsp_preset": "bass",
            }

    class _FakeWS:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def __aiter__(self):
            self._sent = False
            return self

        async def __anext__(self):
            if self._sent:
                raise asyncio.CancelledError
            self._sent = True
            return _FakeMsg()

    client = MagicMock()
    client.base_url = "http://127.0.0.1:8198"
    client._session = MagicMock(ws_connect=lambda *_a, **_k: _FakeWS())
    coord = MediaHubCoordinator(hass, client, entry)
    coord.data = {}
    await coord._ws_loop()
    assert coord.data["playback"]["state"] == "playing"
    assert coord.data["dsp_preset"] == "bass"
