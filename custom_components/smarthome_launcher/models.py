"""Typed data models for Smart Home Launcher."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from .const import (
    DEFAULT_AMBILIGHT_MODE,
    DEFAULT_SCREENSAVER_SCENARIO,
    DEVICE_CLASS_ANDROID_TV,
    EXCLUDED_UPDATE_SOURCES,
)

_COMMIT_HASH_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _is_commit_hash(version: str | None) -> bool:
    return bool(version and _COMMIT_HASH_RE.match(version.strip()))


def _is_semver_like(version: str | None) -> bool:
    if not version:
        return False
    cleaned = version.strip().lstrip("vV")
    return "." in cleaned and any(ch.isdigit() for ch in cleaned)


if TYPE_CHECKING:
    from .ambilight_sync import AmbilightSyncCoordinator
    from .coordinator import SmartHomeLauncherCoordinator
    from .media_hub_coordinator import MediaHubCoordinator
    from .transport_hub import TransportHub


@dataclass(slots=True)
class UpdateStoreItem:
    """Represents a single managed updater from a device's Update Store."""

    item_id: str
    name: str
    source: str = "builtin"
    installed_version: str | None = None
    latest_version: str | None = None
    update_available: bool = False
    in_progress: bool = False
    progress: int | None = None
    release_summary: str | None = None
    release_url: str | None = None
    package_name: str | None = None
    installed: bool = True
    enabled: bool = True
    phase: str | None = None
    status_message: str | None = None
    install_method: str | None = None
    last_error: str | None = None
    last_checked: str | None = None
    provider_id: str = ""
    category: str = ""
    category_label: str = ""
    origin: str = "local"
    icon_url: str | None = None
    skipped_version: str | None = None

    def is_ha_origin(self) -> bool:
        """Return True for any item originating from Home Assistant (loop guard)."""
        return (
            self.origin.lower() == "homeassistant"
            or self.provider_id.lower() == "update-source-homeassistant"
            or self.category.lower() in ("home_assistant", "fleet_ha")
            or self.source.lower() in EXCLUDED_UPDATE_SOURCES
            or self.source.lower() in ("ha", "homeassistant", "home_assistant")
            or self.item_id.startswith(("ha_fleet:", "update."))
        )

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> UpdateStoreItem | None:
        """Parse an UpdateStoreItem from Companion/WS JSON, excluding HA fleet mirrors."""
        item_id = str(raw.get("id") or raw.get("item_id") or "").strip()
        if not item_id:
            return None
        source = (
            str(raw.get("source") or raw.get("provider") or "builtin").strip().lower()
        )
        provider_id = str(raw.get("provider_id") or "").strip().lower()
        category = str(raw.get("category") or "").strip().lower()
        origin = str(raw.get("origin") or "local").strip().lower()
        if (
            source in EXCLUDED_UPDATE_SOURCES
            or source in ("ha", "homeassistant", "home_assistant")
            or origin == "homeassistant"
            or provider_id == "update-source-homeassistant"
            or category in ("home_assistant", "fleet_ha")
            or item_id.startswith(("ha_fleet:", "update."))
        ):
            return None
        installed = bool(raw.get("installed", True))
        enabled = bool(raw.get("enabled", True))
        if not installed or not enabled:
            return None
        inst_ver = _opt_str(raw.get("installed_version") or raw.get("current_version"))
        lat_ver = _opt_str(raw.get("latest_version") or raw.get("available_version"))
        raw_progress = (
            raw["progress"] if raw.get("progress") is not None else raw.get("percent")
        )
        progress = (
            int(raw_progress)
            if isinstance(raw_progress, (int, float))
            and not isinstance(raw_progress, bool)
            else None
        )
        if progress is not None:
            progress = max(0, min(100, progress))
        status_message = _opt_str(raw.get("status_message") or raw.get("status"))
        nightly_vs_stable = (
            _is_commit_hash(inst_ver)
            and not _is_commit_hash(lat_ver)
            and _is_semver_like(lat_ver)
        )
        avail = bool(raw.get("update_available", False))
        if nightly_vs_stable:
            avail = False
            if not status_message or (
                inst_ver is not None and inst_ver not in status_message
            ):
                status_message = f"Nightly build ({inst_ver}) · latest stable {lat_ver}"
        elif not avail and inst_ver and lat_ver:
            try:
                from .faserf_update import is_newer as _semver_is_newer

                avail = bool(_semver_is_newer(lat_ver, inst_ver))
            except ImportError:
                avail = inst_ver.lstrip("vV") != lat_ver.lstrip("vV")
        return cls(
            item_id=item_id,
            name=str(raw.get("name") or raw.get("title") or item_id),
            source=source,
            installed_version=inst_ver,
            latest_version=lat_ver,
            update_available=avail,
            in_progress=bool(raw.get("in_progress", False)),
            progress=progress,
            release_summary=_opt_str(raw.get("release_notes") or raw.get("summary")),
            release_url=_opt_str(raw.get("release_url")),
            package_name=_opt_str(raw.get("package_name") or raw.get("package")),
            installed=installed,
            enabled=enabled,
            phase=_opt_str(raw.get("phase")),
            status_message=status_message,
            install_method=_opt_str(raw.get("install_method")),
            last_error=_opt_str(raw.get("last_error") or raw.get("error")),
            last_checked=_opt_str(raw.get("last_checked") or raw.get("updated_at")),
            provider_id=provider_id,
            category=category,
            category_label=str(raw.get("category_label") or "").strip(),
            origin=origin,
            icon_url=_opt_str(raw.get("icon_url")),
            skipped_version=_opt_str(raw.get("skipped_version")),
        )


@dataclass(slots=True)
class ProfileInfo:
    """Summary of a launcher user profile (no PIN/salt fields)."""

    profile_id: str
    name: str
    child: bool = False


@dataclass(slots=True)
class MediaState:
    """Current media playback state."""

    state: str = "idle"
    title: str | None = None
    artist: str | None = None
    series_title: str | None = None
    album: str | None = None
    artwork_url: str | None = None
    app_id: str | None = None
    app_name: str | None = None
    media_source: str | None = None
    visual_mode: str | None = None
    duration: int | None = None
    position: int | None = None
    position_updated_at: datetime | None = None
    paused_at: datetime | None = None
    volume_level: float | None = None
    is_volume_muted: bool | None = None


@dataclass(slots=True)
class DeviceVitals:
    """Live device telemetry reported over Companion /ws or polling."""

    cpu_percent: float | None = None
    ram_percent: float | None = None
    storage_free_percent: float | None = None
    net_rx_kbps: float | None = None
    net_tx_kbps: float | None = None
    error_count: int = 0
    screen_on: bool | None = None
    local_adb_ready: bool = False
    accessibility_ready: bool = False
    ambilight_active: bool = False


@dataclass(slots=True)
class LauncherState:
    """Unified state snapshot held by SmartHomeLauncherCoordinator."""

    online: bool = False
    device_id: str = ""
    device_name: str = ""
    device_class: str = DEVICE_CLASS_ANDROID_TV
    launcher_version: str | None = None
    active_transport: str | None = None
    native_ha_connected: bool = False
    foreground_app: str | None = None
    foreground_app_name: str | None = None
    installed_apps: dict[str, str] = field(default_factory=dict)
    profiles: list[ProfileInfo] = field(default_factory=list)
    active_profile_id: str | None = None
    themes: list[str] = field(default_factory=list)
    active_theme: str | None = None
    home_banner_text: str = ""
    screensaver_active: bool = False
    screensaver_scenario: str = DEFAULT_SCREENSAVER_SCENARIO
    ambilight_enabled: bool = False
    ambilight_mode: str = DEFAULT_AMBILIGHT_MODE
    private_dns_enabled: bool = False
    media: MediaState = field(default_factory=MediaState)
    media_library: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    visual_mode: str | None = None
    routine_studio_ready: bool | None = None
    vitals: DeviceVitals = field(default_factory=DeviceVitals)
    updates: dict[str, UpdateStoreItem] = field(default_factory=dict)
    capabilities: list[str] = field(default_factory=list)
    last_backup_at: str | None = None
    tcl_tv_supported: bool = False
    audio_only: bool = False
    audio_only_mode: str = "none"
    audio_output: str | None = None
    audio_output_options: list[str] = field(
        default_factory=lambda: [
            "auto",
            "speaker",
            "bluetooth",
            "speaker_and_bluetooth",
            "headphone",
            "speaker_and_headphone",
            "hdmi_arc",
            "spdif",
        ]
    )


@dataclass(slots=True)
class LauncherRuntimeData:
    """Runtime data stored on ConfigEntry.runtime_data."""

    coordinator: SmartHomeLauncherCoordinator | None = None
    hub: TransportHub | None = None
    ambilight: AmbilightSyncCoordinator | None = None
    media_hub_coordinator: MediaHubCoordinator | None = None


def _opt_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
