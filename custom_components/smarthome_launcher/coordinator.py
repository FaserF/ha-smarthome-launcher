"""Push-first DataUpdateCoordinator for Smart Home Launcher."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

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
        """Patch progress for a single Update Store item."""
        item_id = str(payload.get("id") or payload.get("item_id") or "").strip()
        if not item_id or item_id not in self._state.updates:
            return
        item = self._state.updates[item_id]
        item.in_progress = bool(payload.get("in_progress", True))
        pct = (
            payload.get("percent") if "percent" in payload else payload.get("progress")
        )
        if isinstance(pct, (int, float)):
            item.progress = max(0, min(100, int(pct)))
        if not item.in_progress and payload.get("installed_version"):
            item.installed_version = str(payload["installed_version"])
            item.update_available = False
            item.progress = None
        self.async_set_updated_data(self._state)

    @callback
    def handle_push_event(self, event: dict[str, Any]) -> None:
        """Merge push event from Companion /ws or androidtvremote2 callbacks."""
        event_type = str(event.get("type") or "").lower()
        raw_data = event.get("data")
        data: dict[str, Any] = raw_data if isinstance(raw_data, dict) else event
        if event_type == "update_progress":
            self.apply_update_progress(data)
            return
        if event_type == "updates_snapshot":
            items = data.get("updates") or data.get("items") or []
            if isinstance(items, list):
                self.apply_updates_snapshot(items)
            return
        if event_type == "vitals" or "cpu_percent" in data or "ram_percent" in data:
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
            if isinstance(val, (int, float)):
                setattr(v, dst, round(float(val), 1))
        if isinstance(data.get("error_count"), int):
            v.error_count = data["error_count"]
        for bkey in ("screen_on", "local_adb_ready", "accessibility_ready"):
            if isinstance(data.get(bkey), bool):
                setattr(v, bkey, data[bkey])

    def _merge_common_fields(self, data: dict[str, Any]) -> None:
        if "foreground_app" in data:
            self._state.foreground_app = (
                str(data["foreground_app"]) if data["foreground_app"] else None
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
        if isinstance(data.get("volume_level"), (int, float)):
            self._state.media.volume_level = max(
                0.0, min(1.0, float(data["volume_level"]))
            )
        if isinstance(data.get("is_volume_muted"), bool):
            self._state.media.is_volume_muted = data["is_volume_muted"]
        if isinstance(data.get("media"), dict):
            m = data["media"]
            for key in (
                "state",
                "title",
                "artist",
                "album",
                "artwork_url",
                "app_id",
                "app_name",
            ):
                if key in m:
                    setattr(self._state.media, key, m[key])
            if isinstance(m.get("volume_level"), (int, float)):
                self._state.media.volume_level = max(
                    0.0, min(1.0, float(m["volume_level"]))
                )
            if isinstance(m.get("is_volume_muted"), bool):
                self._state.media.is_volume_muted = m["is_volume_muted"]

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
