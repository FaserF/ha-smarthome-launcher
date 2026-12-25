"""Tests for native MQTT-first transport and SemVer update comparison."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.smarthome_launcher.const import (
    TRANSPORT_ADB,
    TRANSPORT_MQTT,
    TRANSPORT_PRIORITY,
)
from custom_components.smarthome_launcher.models import UpdateStoreItem
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.transport_mqtt import MqttTransport


def test_transport_priority_is_mqtt_first_adb_last() -> None:
    assert TRANSPORT_PRIORITY[0] == TRANSPORT_MQTT
    assert TRANSPORT_PRIORITY[-1] == TRANSPORT_ADB


def test_update_store_item_uses_semver_comparison() -> None:
    same = UpdateStoreItem.from_dict(
        {"id": "app", "name": "App", "installed_version": "v1.2.0", "latest_version": "1.2.0"}
    )
    assert same is not None and same.update_available is False

    downgrade = UpdateStoreItem.from_dict(
        {"id": "app", "name": "App", "installed_version": "1.3.0", "latest_version": "1.2.0"}
    )
    assert downgrade is not None and downgrade.update_available is False

    upgrade = UpdateStoreItem.from_dict(
        {"id": "app", "name": "App", "installed_version": "1.2.0", "latest_version": "v1.3.3"}
    )
    assert upgrade is not None and upgrade.update_available is True


@pytest.mark.asyncio
async def test_mqtt_transport_events_and_no_adb_when_connected() -> None:
    events: list[tuple[str, dict]] = []
    hass = MagicMock()
    hass.config.components = {"mqtt"}
    tr = MqttTransport(
        hass, "pixel_10_pro", on_event=lambda ev, data: events.append((ev, data))
    )

    # Simulate retained LWT availability + update item push
    tr._handle_message(
        SimpleNamespace(topic="faserf/pixel_10_pro/availability", payload=b"online")
    )
    assert tr.connected is True
    tr._handle_message(
        SimpleNamespace(
            topic="faserf/pixel_10_pro/update/launcher/state",
            payload=b'{"installed_version":"0.5.7","latest_version":"0.5.10","update_available":true}',
        )
    )
    snap = tr.get_snapshot()
    assert snap["updates"][0]["id"] == "launcher"
    assert snap["updates"][0]["latest_version"] == "0.5.10"
    assert any(ev == "update_item" for ev, _ in events)

    # TransportHub skips ADB when MQTT is connected (saves battery)
    adb = MagicMock()
    adb.connected = False
    adb.async_connect = AsyncMock(return_value=True)
    tr.async_connect = AsyncMock(return_value=True)  # type: ignore[method-assign]
    hub = TransportHub(mqtt=tr, adb=adb)
    await hub.async_start()
    assert hub.active_transport == TRANSPORT_MQTT
    adb.async_connect.assert_not_awaited()
