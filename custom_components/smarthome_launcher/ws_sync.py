"""Persistent settings, ambient kiosk config, and backup sync stores."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    DOMAIN,
    STORAGE_KEY_AMBIENT,
    STORAGE_KEY_BACKUPS,
    STORAGE_KEY_SETTINGS,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_AMBIENT_SETTINGS: dict[str, Any] = {
    "interval_seconds": 60,
    "wallpaper_source": "all",
    "custom_url": "",
    "show_weather": True,
    "show_energy": True,
    "show_calendar": True,
    "show_media": True,
    "show_updates": True,
    "show_seconds": False,
    "energy_saver": True,
    "show_notifications": True,
    "show_ai_briefing": True,
    "show_appliances": True,
    "show_transit": True,
    "show_news": True,
    "show_media_picks": True,
    "show_fleet_pill": True,
    "living_room_chat_privacy": True,
    "dim_level": 0.35,
    "spatial_depth_mode": "subtle",
    "force_locale": "auto",
    "wallpaper_motion": True,
}

_VALID_SPATIAL_MODES = frozenset({"off", "subtle", "cinema"})
_VALID_FORCE_LOCALES = frozenset({"auto", "de", "en"})

_BOOL_KEYS = frozenset(
    {
        "show_weather",
        "show_energy",
        "show_calendar",
        "show_media",
        "show_updates",
        "show_seconds",
        "energy_saver",
        "show_notifications",
        "show_ai_briefing",
        "show_appliances",
        "show_transit",
        "show_news",
        "show_media_picks",
        "show_fleet_pill",
        "living_room_chat_privacy",
        "wallpaper_motion",
    }
)


def _get_store(hass: HomeAssistant, key: str) -> Store[dict[str, Any]]:
    cache_key = f"{DOMAIN}_store_{key}"
    store = hass.data.get(cache_key)
    if store is None:
        store = Store(hass, STORAGE_VERSION, key)
        hass.data[cache_key] = store
    return store


def sanitize_ambient_settings(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Merge and clamp generic ambient screensaver settings."""
    merged = dict(DEFAULT_AMBIENT_SETTINGS)
    if not isinstance(raw, dict):
        return merged
    for key in _BOOL_KEYS:
        if key in raw:
            merged[key] = bool(raw[key])
    if isinstance(raw.get("interval_seconds"), (int, float)):
        merged["interval_seconds"] = max(10, min(3600, int(raw["interval_seconds"])))
    if isinstance(raw.get("dim_level"), (int, float)):
        merged["dim_level"] = round(max(0.0, min(0.95, float(raw["dim_level"]))), 2)
    for key in ("wallpaper_source", "custom_url"):
        if isinstance(raw.get(key), str):
            merged[key] = raw[key].strip()[:512]
    raw_spatial = raw.get("spatial_depth_mode")
    if isinstance(raw_spatial, str):
        norm = raw_spatial.strip().lower()
        if norm in ("none", "false", "0"):
            norm = "off"
        elif norm in ("cinematic", "high", "strong"):
            norm = "cinema"
        merged["spatial_depth_mode"] = (
            norm if norm in _VALID_SPATIAL_MODES else "subtle"
        )
    raw_locale = raw.get("force_locale")
    if isinstance(raw_locale, str):
        norm_loc = raw_locale.strip().lower()
        merged["force_locale"] = (
            norm_loc if norm_loc in _VALID_FORCE_LOCALES else "auto"
        )
    return merged


async def async_load_ambient_settings(hass: HomeAssistant) -> dict[str, Any]:
    """Load persisted generic ambient screensaver settings."""
    data = await _get_store(hass, STORAGE_KEY_AMBIENT).async_load()
    return sanitize_ambient_settings(data if isinstance(data, dict) else None)


async def async_save_ambient_settings(
    hass: HomeAssistant, patch: dict[str, Any]
) -> dict[str, Any]:
    """Merge, persist, and return ambient screensaver settings."""
    current = await async_load_ambient_settings(hass)
    updated = sanitize_ambient_settings({**current, **patch})
    await _get_store(hass, STORAGE_KEY_AMBIENT).async_save(updated)
    return updated


async def async_get_synced_settings(
    hass: HomeAssistant, device_id: str | None = None
) -> dict[str, Any]:
    """Return stored secret-redacted settings snapshot(s)."""
    data = await _get_store(hass, STORAGE_KEY_SETTINGS).async_load() or {}
    if device_id:
        entry = data.get(device_id)
        return entry if isinstance(entry, dict) else {}
    return data if isinstance(data, dict) else {}


async def async_save_synced_settings(
    hass: HomeAssistant, device_id: str, settings: dict[str, Any]
) -> dict[str, Any]:
    """Persist secret-redacted settings snapshot for a device."""
    store = _get_store(hass, STORAGE_KEY_SETTINGS)
    all_data = await store.async_load()
    data: dict[str, Any] = all_data if isinstance(all_data, dict) else {}
    sanitized = {
        k: v
        for k, v in settings.items()
        if not any(s in k.lower() for s in ("token", "secret", "password", "api_key"))
    }
    data[device_id] = sanitized
    await store.async_save(data)
    return sanitized


async def async_record_backup_metadata(
    hass: HomeAssistant, device_id: str, meta: dict[str, Any]
) -> dict[str, Any]:
    """Record latest backup metadata for a device."""
    store = _get_store(hass, STORAGE_KEY_BACKUPS)
    all_data = await store.async_load()
    data: dict[str, Any] = all_data if isinstance(all_data, dict) else {}
    records = list(data.get(device_id) or [])
    records.insert(0, meta)
    data[device_id] = records[:20]
    await store.async_save(data)
    return meta


async def async_list_backups(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, Any]]:
    """Return recorded backup metadata entries for a device."""
    data = await _get_store(hass, STORAGE_KEY_BACKUPS).async_load()
    if not isinstance(data, dict):
        return []
    records = data.get(device_id)
    return records if isinstance(records, list) else []
