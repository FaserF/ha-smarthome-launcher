"""Push-first DataUpdateCoordinator for Smart Home Launcher."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

try:
    from homeassistant.helpers.update_coordinator import (  # type: ignore[attr-defined,no-redef]
        UpdateFailedUnreachable,
    )
except ImportError:  # pragma: no cover - HA < 2026.12 fallback
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc,assignment]

from .const import (
    CONF_DEVICE_CLASS,
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DEVICE_CLASS_ANDROID_TV,
    DOMAIN,
)
from .exceptions import CannotConnect, CommandTimeout, InvalidAuth
from .models import DeviceVitals, LauncherState, ProfileInfo, UpdateStoreItem
from .transport_hub import TransportHub

_LOGGER = logging.getLogger(__name__)

_FLAT_MEDIA_KEYS: tuple[tuple[str, str], ...] = (
    ("media_state", "state"),
    ("title", "title"),
    ("media_title", "title"),
    ("artist", "artist"),
    ("media_artist", "artist"),
    ("album", "album"),
    ("media_album_name", "album"),
    ("series_title", "series_title"),
    ("series", "series_title"),
    ("artwork_url", "artwork_url"),
    ("media_image_url", "artwork_url"),
    ("entity_picture", "artwork_url"),
    ("app_id", "app_id"),
    ("app_name", "app_name"),
    ("duration", "duration"),
    ("media_duration", "duration"),
    ("duration_ms", "duration_ms"),
    ("position", "position"),
    ("media_position", "position"),
    ("position_ms", "position_ms"),
    ("position_updated_at", "position_updated_at"),
    ("media_position_updated_at", "position_updated_at"),
)


def _extract_flat_media(data: dict[str, Any]) -> dict[str, Any]:
    extracted: dict[str, Any] = {}
    for src, dst in _FLAT_MEDIA_KEYS:
        if src in data and dst not in extracted:
            extracted[dst] = data[src]
    return extracted


def _parse_seconds(
    payload: dict[str, Any], sec_key: str, alt_sec_key: str, ms_key: str
) -> tuple[int | None, bool]:
    for key, scale in ((sec_key, 1.0), (alt_sec_key, 1.0), (ms_key, 0.001)):
        if key in payload:
            raw = payload[key]
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                return max(0, int(raw * scale)), True
            return None, True
    return None, False


def _parse_timestamp(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        return dt_util.as_utc(raw) if raw.tzinfo is not None else raw
    if isinstance(raw, str) and raw.strip():
        parsed = dt_util.parse_datetime(raw.strip())
        if parsed is not None:
            return dt_util.as_utc(parsed) if parsed.tzinfo is not None else parsed
    return None


class SmartHomeLauncherCoordinator(DataUpdateCoordinator[LauncherState]):
    """Coordinates push events and periodic health/update refreshes."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        hub: TransportHub,
    ) -> None:
        scan_interval = int(
            entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=max(10, scan_interval)),
            config_entry=entry,
        )
        self.hub = hub
        self._state = LauncherState(
            device_id=str(entry.data.get(CONF_DEVICE_ID, entry.entry_id)),
            device_name=str(entry.data.get(CONF_DEVICE_NAME, entry.title)),
            device_class=str(
                entry.data.get(CONF_DEVICE_CLASS, DEVICE_CLASS_ANDROID_TV)
            ),
        )
        self._update_listeners: list[Any] = []
        self.data = self._state

    def register_update_catalog_listener(self, cb: Any) -> None:
        """Register callback invoked whenever dynamic update items change."""
        self._update_listeners.append(cb)

    def _notify_update_catalog(self) -> None:
        for cb in list(self._update_listeners):
            cb(self._state.updates)

    def apply_updates_snapshot(self, raw_items: list[dict[str, Any]]) -> None:
        """Replace device Update Store items from Companion or HA WS push."""
        parsed: dict[str, UpdateStoreItem] = {}
        for raw in raw_items:
            if not isinstance(raw, dict):
                continue
            item = UpdateStoreItem.from_dict(raw)
            if item is not None:
                parsed[item.item_id] = item
        self._state.updates = parsed
        self._notify_update_catalog()
        self.async_set_updated_data(self._state)

    def apply_update_progress(self, payload: dict[str, Any]) -> None:
        """Patch progress and status fields for a single Update Store item."""
        item_id = str(payload.get("id") or payload.get("item_id") or "").strip()
        if not item_id:
            return
        if item_id not in self._state.updates:
            if not (payload.get("name") or payload.get("title")):
                return
            created = UpdateStoreItem.from_dict(payload)
            if created is None:
                return
            self._state.updates[created.item_id] = created
            self._notify_update_catalog()
            self.async_set_updated_data(self._state)
            return
        item = self._state.updates[item_id]
        item.in_progress = bool(payload.get("in_progress", True))
        pct = (
            payload.get("percent") if "percent" in payload else payload.get("progress")
        )
        if isinstance(pct, (int, float)) and not isinstance(pct, bool):
            item.progress = max(0, min(100, int(pct)))
        if "phase" in payload:
            raw_phase = payload["phase"]
            item.phase = (
                str(raw_phase).strip() or None if raw_phase is not None else None
            )
        if "status_message" in payload or "status" in payload:
            raw_status = (
                payload["status_message"]
                if "status_message" in payload
                else payload.get("status")
            )
            item.status_message = (
                str(raw_status).strip() or None if raw_status is not None else None
            )
        if "install_method" in payload:
            raw_method = payload["install_method"]
            item.install_method = (
                str(raw_method).strip() or None if raw_method is not None else None
            )
        if "last_error" in payload or "error" in payload:
            raw_err = (
                payload["last_error"]
                if "last_error" in payload
                else payload.get("error")
            )
            item.last_error = (
                str(raw_err).strip() or None if raw_err is not None else None
            )
        if "last_checked" in payload or "updated_at" in payload:
            raw_chk = (
                payload["last_checked"]
                if "last_checked" in payload
                else payload.get("updated_at")
            )
            item.last_checked = (
                str(raw_chk).strip() or None if raw_chk is not None else None
            )
        if payload.get("latest_version"):
            item.latest_version = str(payload["latest_version"])
        if "update_available" in payload:
            item.update_available = bool(payload["update_available"])
        if payload.get("installed_version"):
            item.installed_version = str(payload["installed_version"])
        if not item.in_progress and payload.get("installed_version"):
            if "update_available" not in payload:
                item.update_available = False
            item.progress = None
        self.async_set_updated_data(self._state)

    @callback
    def handle_push_event(self, event: dict[str, Any]) -> None:
        """Merge push event from MQTT, Companion /ws or androidtvremote2 callbacks."""
        event_type = str(event.get("type") or "").lower()
        raw_data = event.get("data")
        data: dict[str, Any] = raw_data if isinstance(raw_data, dict) else event
        if event_type == "availability":
            self._state.online = bool(data.get("online", False))
            self._state.active_transport = self.hub.active_transport
            self.async_set_updated_data(self._state)
            return
        if event_type in ("update_progress", "update_item"):
            self.apply_update_progress(data)
            return
        if event_type == "updates_snapshot":
            items = data.get("updates") or data.get("items") or []
            if isinstance(items, list):
                self.apply_updates_snapshot(items)
            return
        if (
            event_type == "vitals"
            or "cpu_percent" in data
            or "ram_percent" in data
            or "ram_used_pct" in data
            or "storage_free_gb" in data
        ):
            self._merge_vitals(data)
        self._merge_common_fields(data)
        self._state.online = True
        self._state.active_transport = self.hub.active_transport
        self.async_set_updated_data(self._state)

    def apply_ws_status(self, payload: dict[str, Any]) -> None:
        """Merge proactive smarthome_launcher/status or flick_tv/status message."""
        self._state.online = True
        self._state.native_ha_connected = True
        if payload.get("version"):
            self._state.launcher_version = str(payload["version"])
        if payload.get("device_class"):
            self._state.device_class = str(payload["device_class"])
        if payload.get("current_app") is not None:
            self._state.foreground_app = str(payload["current_app"]) or None
        if isinstance(payload.get("capabilities"), list):
            self._state.capabilities = [str(c) for c in payload["capabilities"]]
        if isinstance(payload.get("profiles"), list):
            profiles: list[ProfileInfo] = []
            for p in payload["profiles"]:
                if isinstance(p, dict) and p.get("id"):
                    profiles.append(
                        ProfileInfo(
                            profile_id=str(p["id"]),
                            name=str(p.get("name") or p["id"]),
                            child=bool(p.get("child", False)),
                        )
                    )
            self._state.profiles = profiles
        if payload.get("profile"):
            prof = payload["profile"]
            self._state.active_profile_id = (
                str(prof.get("id")) if isinstance(prof, dict) else str(prof)
            )
        if isinstance(payload.get("themes"), list):
            self._state.themes = [str(t) for t in payload["themes"]]
        if payload.get("theme"):
            self._state.active_theme = str(payload["theme"])
        if isinstance(payload.get("media"), dict) or isinstance(
            payload.get("now_playing"), dict
        ):
            self._merge_common_fields(payload)
        if isinstance(payload.get("updates"), list):
            self.apply_updates_snapshot(payload["updates"])
            return
        self.async_set_updated_data(self._state)

    def _merge_vitals(self, data: dict[str, Any]) -> None:
        v: DeviceVitals = self._state.vitals
        for src, dst in (
            ("cpu_percent", "cpu_percent"),
            ("ram_percent", "ram_percent"),
            ("storage_free_percent", "storage_free_percent"),
            ("net_rx_kbps", "net_rx_kbps"),
            ("net_tx_kbps", "net_tx_kbps"),
        ):
            val = data.get(src)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                setattr(v, dst, round(float(val), 1))
        if (
            "ram_percent" not in data
            and isinstance(data.get("ram_used_pct"), (int, float))
            and not isinstance(data.get("ram_used_pct"), bool)
        ):
            v.ram_percent = round(float(data["ram_used_pct"]), 1)
        if "storage_free_percent" not in data:
            free_gb = data.get("storage_free_gb")
            total_gb = data.get("storage_total_gb")
            if (
                isinstance(free_gb, (int, float))
                and not isinstance(free_gb, bool)
                and isinstance(total_gb, (int, float))
                and not isinstance(total_gb, bool)
                and float(total_gb) > 0
            ):
                v.storage_free_percent = round(
                    (float(free_gb) / float(total_gb)) * 100.0, 1
                )
        if isinstance(data.get("error_count"), int) and not isinstance(
            data.get("error_count"), bool
        ):
            v.error_count = data["error_count"]
        for bkey in ("screen_on", "local_adb_ready", "accessibility_ready"):
            if isinstance(data.get(bkey), bool):
                setattr(v, bkey, data[bkey])
        if "local_adb_ready" not in data and isinstance(data.get("adb_ready"), bool):
            v.local_adb_ready = data["adb_ready"]

    def _merge_common_fields(self, data: dict[str, Any]) -> None:
        if "foreground_app" in data:
            self._state.foreground_app = (
                str(data["foreground_app"]) if data["foreground_app"] else None
            )
        elif "foreground" in data:
            self._state.foreground_app = (
                str(data["foreground"]) if data["foreground"] else None
            )
        if "foreground_app_name" in data:
            self._state.foreground_app_name = (
                str(data["foreground_app_name"])
                if data["foreground_app_name"]
                else None
            )
        if "launcher_version" in data and data["launcher_version"]:
            self._state.launcher_version = str(data["launcher_version"])
        if "device_class" in data and data["device_class"]:
            self._state.device_class = str(data["device_class"])
        if isinstance(data.get("capabilities"), list):
            self._state.capabilities = [str(c) for c in data["capabilities"]]
        if isinstance(data.get("screen_on"), bool):
            self._state.vitals.screen_on = data["screen_on"]
        if isinstance(data.get("local_adb_ready"), bool):
            self._state.vitals.local_adb_ready = data["local_adb_ready"]
        elif isinstance(data.get("adb_ready"), bool):
            self._state.vitals.local_adb_ready = data["adb_ready"]
        if isinstance(data.get("volume_level"), (int, float)):
            self._state.media.volume_level = max(
                0.0, min(1.0, float(data["volume_level"]))
            )
        if isinstance(data.get("is_volume_muted"), bool):
            self._state.media.is_volume_muted = data["is_volume_muted"]
        if isinstance(data.get("media_library"), dict):
            self._merge_media_library(data["media_library"])
        media_raw = (
            data["media"]
            if isinstance(data.get("media"), dict)
            else (
                data["now_playing"]
                if isinstance(data.get("now_playing"), dict)
                else None
            )
        )
        if media_raw is not None:
            self._merge_media_dict(media_raw)
        else:
            flat_media = _extract_flat_media(data)
            if flat_media:
                self._merge_media_dict(flat_media)

    def _merge_media_library(self, raw_library: dict[str, Any]) -> None:
        normalized: dict[str, list[dict[str, Any]]] = dict(self._state.media_library)
        for key, items in raw_library.items():
            norm_key = str(key).strip().lower()
            if norm_key and isinstance(items, list):
                normalized[norm_key] = [
                    dict(item) for item in items if isinstance(item, dict)
                ]
        self._state.media_library = normalized

    def _merge_media_dict(self, m: dict[str, Any]) -> None:
        if isinstance(m.get("library"), dict):
            self._merge_media_library(m["library"])
        media = self._state.media
        prev_state = (media.state or "").lower()
        for key in ("state", "title", "artist", "app_id", "app_name"):
            if key in m:
                setattr(media, key, m[key])
        if "album" in m or "media_album_name" in m:
            raw_album = m["album"] if "album" in m else m["media_album_name"]
            media.album = str(raw_album) if raw_album else None
        if "artwork_url" in m or "media_image_url" in m or "entity_picture" in m:
            raw_art = (
                m["artwork_url"]
                if "artwork_url" in m
                else m.get("media_image_url", m.get("entity_picture"))
            )
            media.artwork_url = str(raw_art) if raw_art else None
        if "series_title" in m or "series" in m:
            raw_series = m["series_title"] if "series_title" in m else m["series"]
            media.series_title = str(raw_series) if raw_series else None
        if "app_id" not in m and "package" in m:
            media.app_id = m["package"]
        dur_val, has_dur = _parse_seconds(
            m, "duration", "media_duration", "duration_ms"
        )
        if has_dur:
            media.duration = dur_val
        pos_val, has_pos = _parse_seconds(
            m, "position", "media_position", "position_ms"
        )
        if has_pos:
            media.position = pos_val
        if "position_updated_at" in m or "media_position_updated_at" in m:
            raw_ts = (
                m["position_updated_at"]
                if "position_updated_at" in m
                else m["media_position_updated_at"]
            )
            media.position_updated_at = _parse_timestamp(raw_ts)
        elif has_pos:
            media.position_updated_at = (
                dt_util.utcnow() if media.position is not None else None
            )
        new_state = (media.state or "idle").lower()
        if new_state == "paused":
            if prev_state != "paused" or media.paused_at is None:
                media.paused_at = dt_util.utcnow()
        else:
            media.paused_at = None
        if isinstance(m.get("volume_level"), (int, float)) and not isinstance(
            m["volume_level"], bool
        ):
            media.volume_level = max(0.0, min(1.0, float(m["volume_level"])))
        if isinstance(m.get("is_volume_muted"), bool):
            media.is_volume_muted = m["is_volume_muted"]

    async def _async_update_data(self) -> LauncherState:
        """Refresh state and Update Store snapshot from available transports."""
        try:
            snap = await self.hub.async_get_status_snapshot()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except (CannotConnect, CommandTimeout) as err:
            self._state.online = False
            self._state.active_transport = None
            raise UpdateFailedUnreachable(f"Device unreachable: {err}") from err

        self._state.online = True
        self._state.active_transport = (
            str(snap.get("transport") or self.hub.active_transport or "") or None
        )
        if isinstance(snap.get("vitals"), dict):
            self._merge_vitals(snap["vitals"])
        self._merge_common_fields(snap)

        if self.hub.companion is not None and self.hub.companion.token:
            try:
                apps = await self.hub.companion.async_get_apps()
                self._state.installed_apps = {
                    str(a.get("package") or a.get("id")): str(
                        a.get("label") or a.get("name") or a.get("package")
                    )
                    for a in apps
                    if isinstance(a, dict) and (a.get("package") or a.get("id"))
                }
            except (CannotConnect, CommandTimeout, InvalidAuth) as err:
                _LOGGER.debug("Apps refresh skipped: %s", err)

            try:
                updates = await self.hub.companion.async_get_updates()
                if updates:
                    parsed: dict[str, UpdateStoreItem] = {}
                    for raw in updates:
                        if isinstance(raw, dict):
                            item = UpdateStoreItem.from_dict(raw)
                            if item is not None:
                                parsed[item.item_id] = item
                    self._state.updates = parsed
                    self._notify_update_catalog()
            except (CannotConnect, CommandTimeout, InvalidAuth) as err:
                _LOGGER.debug("Updates refresh skipped: %s", err)

        return self._state
