"""Tests for modular Update Engine v2 items and two-way HA loop prevention."""

from __future__ import annotations

from custom_components.smarthome_launcher.models import UpdateStoreItem


def test_accepts_all_non_ha_update_sources() -> None:
    sources = [
        ("system_os", "update-source-android-system", "system_play", "Android OS"),
        ("play_system", "update-source-android-system", "system_play", "Play System"),
        ("play_store_apps", "update-source-android-system", "system_play", "Play Store"),
        ("aurora_store", "update-source-android-system", "system_play", "Aurora Store"),
        ("antigravity", "update-source-apps", "apps", "Antigravity APK"),
        ("morphe_youtube", "update-source-morphe", "morphe", "YouTube Morphe"),
        ("launcher", "update-source-launcher-ota", "system_play", "Smart Home Launcher"),
        ("launcher_plugins", "update-source-launcher-plugins", "plugins", "Plugins"),
    ]
    for item_id, pid, cat, name in sources:
        item = UpdateStoreItem.from_dict(
            {
                "id": item_id,
                "name": name,
                "provider_id": pid,
                "category": cat,
                "category_label": cat.replace("_", " ").title(),
                "origin": "local",
                "installed_version": "1.0.0",
                "latest_version": "1.1.0",
                "update_available": True,
                "release_url": f"https://example.org/{item_id}",
                "release_notes": "## Notes",
            }
        )
        assert item is not None
        assert item.provider_id == pid
        assert item.category == cat
        assert item.update_available is True
        assert item.is_ha_origin() is False


def test_blocks_all_home_assistant_origin_items_no_loop() -> None:
    blocked = [
        {"id": "update.home_assistant_core", "name": "HA Core", "source": "ha"},
        {"id": "addon_foo", "name": "Addon", "provider_id": "update-source-homeassistant"},
        {"id": "ha_item", "name": "HA Item", "category": "home_assistant"},
        {"id": "ha_item2", "name": "HA Item 2", "origin": "homeassistant"},
        {"id": "ha_fleet:sensor", "name": "Fleet", "source": "builtin"},
    ]
    for raw in blocked:
        assert UpdateStoreItem.from_dict(raw) is None
