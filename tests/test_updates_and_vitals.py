"""Unit tests for Update Store status fields, vitals/common field merging, and tweaks."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    DOMAIN,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.models import UpdateStoreItem
from custom_components.smarthome_launcher.transport_companion import CompanionClient
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.update import (
    SmartHomeLauncherAppUpdateEntity,
)


def _make_coordinator(hass: HomeAssistant) -> SmartHomeLauncherCoordinator:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Living Room TV",
        unique_id="tv-updates-1",
        data={
            CONF_DEVICE_ID: "tv-updates-1",
            CONF_DEVICE_NAME: "Living Room TV",
        },
    )
    entry.add_to_hass(hass)
    companion = MagicMock()
    companion.token = "tok-123"
    companion.connected = True
    companion.async_install_update = AsyncMock(return_value={"ok": True})
    hub = TransportHub(companion=companion)
    return SmartHomeLauncherCoordinator(hass, entry, hub)


@pytest.mark.parametrize(
    ("item_id", "name", "source"),
    [
        ("android_os", "Android TV OS", "os"),
        ("play_system", "Google Play System", "play_system"),
        ("play_store", "Google Play Store", "play_store"),
        ("smarttube", "SmartTube", "github"),
        ("youtube_morphe", "YouTube Morphe", "morphe"),
        ("weather_plugin", "Weather Plugin", "plugins"),
    ],
)
def test_update_store_item_sources_and_status_fields(
    item_id: str, name: str, source: str
) -> None:
    """UpdateStoreItem.from_dict parses all managed sources and status fields."""
    item = UpdateStoreItem.from_dict(
        {
            "id": item_id,
            "name": name,
            "source": source,
            "installed_version": "1.0.0",
            "latest_version": "1.2.0",
            "progress": 0,
            "phase": "downloading",
            "status_message": "Fetching APK",
            "install_method": "adb_pm",
            "last_error": "transient timeout",
            "last_checked": "2026-12-24T06:00:00Z",
        }
    )
    assert item is not None
    assert item.item_id == item_id
    assert item.source == source
    assert item.update_available is True
    assert item.progress == 0
    assert item.phase == "downloading"
    assert item.status_message == "Fetching APK"
    assert item.install_method == "adb_pm"
    assert item.last_error == "transient timeout"
    assert item.last_checked == "2026-12-24T06:00:00Z"


def test_update_store_item_aliases_and_ha_fleet_exclusion() -> None:
    """Aliases (status/error/updated_at) parse cleanly and ha_fleet is excluded."""
    assert (
        UpdateStoreItem.from_dict(
            {"id": "ha_fleet:update.ha_core", "name": "HA Core", "source": "ha_fleet"}
        )
        is None
    )
    item = UpdateStoreItem.from_dict(
        {
            "item_id": "kodi",
            "title": "Kodi",
            "provider": "github",
            "current_version": "21.0",
            "available_version": "21.1",
            "status": "Queued",
            "error": "checksum mismatch",
            "updated_at": "2026-12-24T06:15:00Z",
        }
    )
    assert item is not None
    assert item.status_message == "Queued"
    assert item.last_error == "checksum mismatch"
    assert item.last_checked == "2026-12-24T06:15:00Z"


def test_update_store_item_nightly_hash_vs_semver(hass: HomeAssistant) -> None:
    """Nightly commit hash vs stable semver must not flag an update or mismatch entity state."""
    item = UpdateStoreItem.from_dict(
        {
            "id": "eden",
            "name": "Eden Emulator",
            "source": "forgejo",
            "installed_version": "7855488",
            "latest_version": "0.2.1",
            "update_available": True,
        }
    )
    assert item is not None
    assert item.update_available is False
    assert item.status_message == "Nightly build (7855488) · latest stable 0.2.1"

    coord = _make_coordinator(hass)
    coord.data.updates["eden"] = item
    entity = SmartHomeLauncherAppUpdateEntity(coord, "eden")
    assert entity.installed_version == "7855488"
    assert entity.latest_version == "7855488"


def test_coordinator_apply_update_progress_lifecycle(hass: HomeAssistant) -> None:
    """apply_update_progress patches progress, status fields, errors, and completion."""
    coord = _make_coordinator(hass)
    catalog_events: list[dict[str, UpdateStoreItem]] = []
    coord.register_update_catalog_listener(catalog_events.append)

    # Unknown item without name is safely ignored
    coord.apply_update_progress({"id": "unknown_app", "progress": 50})
    assert "unknown_app" not in coord.data.updates

    # Unknown item with name is safely upserted
    coord.apply_update_progress(
        {
            "id": "smarttube",
            "name": "SmartTube",
            "source": "github",
            "installed_version": "24.0",
            "latest_version": "24.5",
            "in_progress": True,
            "progress": 10,
            "phase": "downloading",
        }
    )
    assert "smarttube" in coord.data.updates
    assert len(catalog_events) == 1

    # Progress + error + status update
    coord.apply_update_progress(
        {
            "id": "smarttube",
            "in_progress": True,
            "percent": 65,
            "phase": "installing",
            "status": "Running pm install",
            "install_method": "root_pm",
            "error": "retrying session",
            "updated_at": "2026-12-24T06:20:00Z",
        }
    )
    item = coord.data.updates["smarttube"]
    assert item.in_progress is True
    assert item.progress == 65
    assert item.phase == "installing"
    assert item.status_message == "Running pm install"
    assert item.install_method == "root_pm"
    assert item.last_error == "retrying session"
    assert item.last_checked == "2026-12-24T06:20:00Z"

    # Completion
    coord.apply_update_progress(
        {
            "id": "smarttube",
            "in_progress": False,
            "installed_version": "24.5",
            "phase": "completed",
            "status_message": "Installed 24.5",
            "last_error": None,
        }
    )
    assert item.in_progress is False
    assert item.installed_version == "24.5"
    assert item.update_available is False
    assert item.progress is None
    assert item.phase == "completed"
    assert item.status_message == "Installed 24.5"
    assert item.last_error is None


async def test_update_entity_attributes_and_install_error(hass: HomeAssistant) -> None:
    """Update entity exposes status attributes and raises HomeAssistantError on failure."""
    coord = _make_coordinator(hass)
    coord.apply_updates_snapshot(
        [
            {
                "id": "smarttube",
                "name": "SmartTube",
                "source": "github",
                "package_name": "com.teamsmart.videomanager.tv",
                "installed_version": "24.0",
                "latest_version": "24.5",
                "phase": "ready",
                "status_message": "Update ready",
                "install_method": "adb_pm",
                "last_error": "disk full",
                "last_checked": "2026-12-24T06:30:00Z",
            }
        ]
    )
    entity = SmartHomeLauncherAppUpdateEntity(coord, "smarttube")
    attrs = entity.extra_state_attributes
    assert attrs == {
        "managed_by": "smarthome_launcher",
        "store_id": "smarttube",
        "source": "github",
        "provider_id": "",
        "category": "",
        "category_label": "",
        "package_name": "com.teamsmart.videomanager.tv",
        "phase": "ready",
        "status_message": "Update ready",
        "install_method": "adb_pm",
        "last_error": "disk full",
        "last_checked": "2026-12-24T06:30:00Z",
        "cached": True,
    }

    assert coord.hub.companion is not None
    coord.hub.companion.async_install_update = AsyncMock(
        return_value={"ok": False, "error": "Signature mismatch"}
    )
    with pytest.raises(HomeAssistantError, match="Signature mismatch"):
        await entity.async_install("24.5", backup=False)

    coord.hub.companion.async_install_update = AsyncMock(return_value={"ok": False})
    with pytest.raises(HomeAssistantError, match="Update install failed"):
        await entity.async_install("24.5", backup=False)

    coord.hub.companion.async_install_update = AsyncMock(return_value={"ok": True})
    coord.async_request_refresh = AsyncMock()
    await entity.async_install("24.5", backup=False)
    coord.async_request_refresh.assert_awaited_once()


def test_coordinator_merge_vitals_and_common_fields_aligned_and_legacy(
    hass: HomeAssistant,
) -> None:
    """_merge_vitals and _merge_common_fields handle aligned and legacy payloads."""
    coord = _make_coordinator(hass)

    # Legacy Companion payload
    coord._merge_vitals(
        {
            "cpu_percent": 22.4,
            "ram_used_pct": 61.25,
            "storage_free_gb": 12.0,
            "storage_total_gb": 32.0,
            "adb_ready": True,
            "screen_on": True,
            "error_count": 2,
        }
    )
    assert coord.data.vitals.cpu_percent == 22.4
    assert coord.data.vitals.ram_percent == 61.2
    assert coord.data.vitals.storage_free_percent == 37.5
    assert coord.data.vitals.local_adb_ready is True
    assert coord.data.vitals.screen_on is True
    assert coord.data.vitals.error_count == 2

    coord._merge_common_fields(
        {
            "foreground": "com.netflix.ninja",
            "now_playing": {
                "package": "com.spotify.tv.android",
                "state": "playing",
                "title": "Track 1",
                "artist": "Artist A",
            },
        }
    )
    assert coord.data.foreground_app == "com.netflix.ninja"
    assert coord.data.media.app_id == "com.spotify.tv.android"
    assert coord.data.media.state == "playing"
    assert coord.data.media.title == "Track 1"
    assert coord.data.media.artist == "Artist A"

    # Aligned payload takes precedence over legacy keys
    coord._merge_vitals(
        {
            "ram_percent": 48.0,
            "ram_used_pct": 99.0,
            "storage_free_percent": 55.5,
            "storage_free_gb": 1.0,
            "storage_total_gb": 100.0,
            "net_rx_kbps": 123.4,
            "net_tx_kbps": 45.6,
            "local_adb_ready": False,
            "adb_ready": True,
            "accessibility_ready": True,
        }
    )
    assert coord.data.vitals.ram_percent == 48.0
    assert coord.data.vitals.storage_free_percent == 55.5
    assert coord.data.vitals.net_rx_kbps == 123.4
    assert coord.data.vitals.net_tx_kbps == 45.6
    assert coord.data.vitals.local_adb_ready is False
    assert coord.data.vitals.accessibility_ready is True

    coord._merge_common_fields(
        {
            "foreground_app": "org.xbmc.kodi",
            "foreground": "com.ignored.app",
            "media": {
                "app_id": "org.xbmc.kodi",
                "state": "paused",
                "title": "Movie",
            },
        }
    )
    assert coord.data.foreground_app == "org.xbmc.kodi"
    assert coord.data.media.app_id == "org.xbmc.kodi"
    assert coord.data.media.state == "paused"
    assert coord.data.media.title == "Movie"


@pytest.mark.asyncio
async def test_companion_set_tweak_payload_format() -> None:
    """CompanionClient.async_set_tweak sends {'key': key, 'value': value}."""
    resp = MagicMock()
    resp.status = 200
    resp.content_type = "application/json"
    resp.text = AsyncMock(return_value=json.dumps({"ok": True}))
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.request = MagicMock(return_value=cm)

    client = CompanionClient(session, "192.0.2.20", 8765, token="tok-123")
    res = await client.async_set_tweak("private_dns", True)
    assert res == {"ok": True}
    session.request.assert_called_once()
    args, kwargs = session.request.call_args
    assert args[0] == "POST"
    assert args[1].endswith("/api/v1/tweaks")
    assert kwargs["json"] == {"key": "private_dns", "value": True}
