"""Tests for smarthome_launcher/* and flick_tv/* WebSocket APIs."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.ambilight_sync import AmbilightSyncCoordinator
from custom_components.smarthome_launcher.const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_SECRET,
    CONF_HOST,
    DATA_COORDINATOR_MAP,
    DOMAIN,
    EVENT_NOTIFICATION_ACTION,
    LEGACY_EVENT_NOTIFICATION_ACTION,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.models import LauncherRuntimeData
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.ws_api import async_register_ws_commands


async def test_ws_commands_and_legacy_alias(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """Verify smarthome_launcher/* and flick_tv/* WS auth, updates, palette, and actions."""
    secret = "c" * 64
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WS TV",
        data={
            CONF_HOST: "192.0.2.55",
            CONF_DEVICE_ID: "ws-tv-1",
            CONF_DEVICE_SECRET: secret,
        },
        options={},
    )
    entry.add_to_hass(hass)
    hub = TransportHub()
    coord = SmartHomeLauncherCoordinator(hass, entry, hub)
    entry.runtime_data = LauncherRuntimeData(
        coordinator=coord,
        hub=hub,
        ambilight=AmbilightSyncCoordinator(hass, entry),
    )
    hass.data.setdefault(DATA_COORDINATOR_MAP, {})[entry.entry_id] = coord
    async_register_ws_commands(hass)

    client = await hass_ws_client(hass)

    # Unauthorized secret rejected
    await client.send_json(
        {
            "id": 1,
            "type": f"{DOMAIN}/connect",
            "device_id": "ws-tv-1",
            "device_secret": "x" * 64,
        }
    )
    msg = await client.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "unauthorized"

    # Primary connect succeeds
    await client.send_json(
        {
            "id": 2,
            "type": f"{DOMAIN}/connect",
            "device_id": "ws-tv-1",
            "device_secret": secret,
        }
    )
    msg = await client.receive_json()
    assert msg["success"] is True
    assert msg["result"]["legacy_alias"] is False

    # Legacy alias connect succeeds
    await client.send_json(
        {
            "id": 3,
            "type": "flick_tv/connect",
            "device_id": "ws-tv-1",
            "device_secret": secret,
        }
    )
    msg = await client.receive_json()
    assert msg["success"] is True
    assert msg["result"]["legacy_alias"] is True

    # updates_snapshot filters ha_fleet
    await client.send_json(
        {
            "id": 4,
            "type": f"{DOMAIN}/updates_snapshot",
            "device_id": "ws-tv-1",
            "device_secret": secret,
            "updates": [
                {"id": "smarttube", "name": "SmartTube", "source": "github"},
                {"id": "ha_fleet:update.x", "source": "ha_fleet"},
            ],
        }
    )
    msg = await client.receive_json()
    assert msg["success"] is True
    assert msg["result"]["count"] == 1

    # ambilight_palette works via WS
    await client.send_json(
        {
            "id": 5,
            "type": f"{DOMAIN}/ambilight_palette",
            "device_id": "ws-tv-1",
            "device_secret": secret,
            "active": True,
            "rgb": [10, 20, 30],
        }
    )
    msg = await client.receive_json()
    assert msg["success"] is True
    assert msg["result"]["mode"] == "event_only"

    # legacy notification_action emits both events
    events: list[str] = []
    hass.bus.async_listen(EVENT_NOTIFICATION_ACTION, lambda _e: events.append("v2"))
    hass.bus.async_listen(
        LEGACY_EVENT_NOTIFICATION_ACTION, lambda _e: events.append("legacy")
    )
    await client.send_json(
        {
            "id": 6,
            "type": "flick_tv/notification_action",
            "device_id": "ws-tv-1",
            "device_secret": secret,
            "notification_id": "n1",
            "action_id": "ok",
        }
    )
    msg = await client.receive_json()
    await hass.async_block_till_done()
    assert msg["success"] is True
    assert set(events) == {"v2", "legacy"}
    _ = MagicMock
