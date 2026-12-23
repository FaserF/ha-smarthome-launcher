"""Unit tests covering faserf_update.version, services, update_base, and fallback transports."""

from __future__ import annotations

import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.smarthome_launcher.const import (
    DATA_COORDINATOR_MAP,
    DOMAIN,
    SERVICE_ADB_COMMAND,
    SERVICE_BACKUP_CONFIG,
    SERVICE_DEBLOAT_PACKAGE,
    SERVICE_GET_BRIEFING_CONTEXT,
    SERVICE_INSTALL_APK,
    SERVICE_LAUNCH_APP,
    SERVICE_OPEN_CAMERA,
    SERVICE_PUSH_WALLPAPERS,
    SERVICE_RESTORE_CONFIG,
    SERVICE_SEND_NOTIFICATION,
    SERVICE_SEND_POINTER,
    SERVICE_SEND_TEXT,
    SERVICE_SET_TWEAK,
    SERVICE_STOP_PROCESS,
    SERVICE_SYNC_SETTINGS,
    SERVICE_UNINSTALL_APP,
)
from custom_components.smarthome_launcher.faserf_update.version import (
    clamp_latest,
    compare_versions,
    is_dev_sha,
    is_mutable_tag,
    is_newer,
    normalize_version,
)
from custom_components.smarthome_launcher.services import (
    _require_privileged,
    _resolve_coordinator,
    async_register_services,
)
from custom_components.smarthome_launcher.update_base import (
    GitHubReleaseCache,
    _find_extracted_component,
    _install_zip_sync,
    clamp_latest_version,
    format_aggregated_release_notes,
    format_fallback_release_notes,
    version_is_newer,
)


def test_faserf_update_version_helpers() -> None:
    assert is_mutable_tag("main") is True
    assert is_mutable_tag("latest") is True
    assert is_mutable_tag("v1.2.3") is False
    assert is_mutable_tag(None) is False

    assert is_dev_sha("dev-abcdef1") is True
    assert is_dev_sha("1.2.3") is False
    assert is_dev_sha(None) is False

    assert normalize_version("v1.2.3") == "1.2.3"
    assert normalize_version("v1.2.3+build.1") == "1.2.3"
    assert normalize_version("  2.0.0  ") == "2.0.0"
    assert normalize_version("") == ""
    assert normalize_version(None) == ""

    assert compare_versions("1.2.0", "1.1.9") == 1
    assert compare_versions("1.2.0", "1.2.0") == 0
    assert compare_versions("1.1.9", "1.2.0") == -1
    assert compare_versions("1.2.0", "1.2.0-beta.1") == 1
    assert compare_versions("1.2.0-beta.2", "1.2.0-beta.1") == 1
    assert compare_versions("1.2.0-beta.1", "1.2.0-alpha.9") == 1
    assert compare_versions("1.2.0-rc.1", "1.2.0-beta.9") == 1
    assert compare_versions("1.2.0-a1", "1.2.0-a2") == -1

    assert is_newer("1.3.0", "1.2.0") is True
    assert is_newer("1.2.0", "1.3.0") is False
    assert is_newer("1.2.0", "1.2.0") is False
    assert is_newer("main", "1.2.0") is False
    assert is_newer("2.0.0-beta.1", "1.9.0") is True
    assert is_newer("2.0.0-beta.1", "2.0.0") is False

    assert clamp_latest("1.0.0", "2.0.0") == "2.0.0"
    assert clamp_latest("2.0.0", "1.0.0") == "2.0.0"
    assert clamp_latest("1.2.3", "invalid") == "invalid"


def test_update_base_helpers_and_zip_install(tmp_path: Path) -> None:
    assert version_is_newer("1.2.0", "1.1.0") is True
    assert version_is_newer("1.0.0", "1.1.0") is False
    assert clamp_latest_version("2.0.0", "1.0.0") == "2.0.0"

    notes = format_fallback_release_notes(
        "Launcher", "1.0.0", "1.2.0", "https://example.invalid/rel"
    )
    assert notes is not None and "1.2.0" in notes
    assert format_fallback_release_notes("Launcher", "1.0.0", "1.2.0", None) is None

    rel = SimpleNamespace(
        tag_name="v1.2.0",
        published_at="2026-12-23T00:00:00Z",
        body="Fix A",
        html_url="https://example.invalid/rel",
    )
    agg = format_aggregated_release_notes(
        [rel], title="Launcher", installed_version="1.0.0", latest_version="1.2.0"
    )
    assert agg is not None and "Fix A" in agg
    assert (
        format_aggregated_release_notes(
            [],
            title="Launcher",
            installed_version="1.0.0",
            latest_version="1.2.0",
            release_url="https://example.invalid/rel",
        )
        is not None
    )

    cache = GitHubReleaseCache(tmp_path / "cache.json", latest_version="1.0.0")
    assert cache.should_fetch() is True

    zpath = tmp_path / "pkg.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr(f"custom_components/{DOMAIN}/__init__.py", "# ok\n")
        zf.writestr(
            f"custom_components/{DOMAIN}/manifest.json",
            f'{{"domain":"{DOMAIN}","version":"1.2.0"}}',
        )
    extract_dir = tmp_path / "stage"
    extract_dir.mkdir()
    with zipfile.ZipFile(zpath) as zf:
        zf.extractall(extract_dir)
    found = _find_extracted_component(extract_dir, DOMAIN)
    assert (found / "__init__.py").is_file()

    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    _install_zip_sync(
        zpath, config_dir=cfg_dir, domain=DOMAIN, expected_version="1.2.0"
    )
    assert (cfg_dir / "custom_components" / DOMAIN / "manifest.json").is_file()


@pytest.mark.asyncio
async def test_services_all_handlers_registered_and_invoked() -> None:
    handlers: dict[str, object] = {}
    hass = MagicMock()
    hass.services.has_service = MagicMock(return_value=False)
    hass.services.async_register = MagicMock(
        side_effect=lambda _d, svc, h, schema=None, supports_response=None: (
            handlers.__setitem__(svc, h)
        )
    )

    comp = MagicMock()
    comp.async_stop_process = AsyncMock()
    comp.async_install_apk_from_url = AsyncMock()
    comp.async_uninstall_app = AsyncMock()
    comp.async_set_tweak = AsyncMock()
    comp.async_debloat_package = AsyncMock()
    comp.async_send_pointer = AsyncMock()
    comp.async_apply_settings_patch = AsyncMock()
    comp.async_export_backup = AsyncMock(return_value={"created_at": "now"})
    comp.async_restore_backup = AsyncMock()

    hub = MagicMock()
    hub.companion = comp
    hub.async_shell = AsyncMock(return_value="uid=0")
    hub.async_launch_app = AsyncMock()
    hub.async_send_text = AsyncMock()

    coord = MagicMock()
    coord.config_entry.entry_id = "e1"
    coord.config_entry.options = {"allow_privileged_actions": True}
    coord.config_entry.runtime_data.hub = hub
    coord.data.device_id = "d1"
    hass.data = {DATA_COORDINATOR_MAP: {"e1": coord}}

    assert _resolve_coordinator(hass, "e1") is coord
    assert _resolve_coordinator(hass, None) is coord
    _require_privileged(coord, "shell")

    coord.config_entry.options = {"allow_privileged_actions": False}
    with pytest.raises(HomeAssistantError):
        _require_privileged(coord, "shell")
    coord.config_entry.options = {"allow_privileged_actions": True}

    async_register_services(hass)

    def _call(data: dict) -> MagicMock:
        c = MagicMock()
        c.data = {"entry_id": "e1", **data}
        return c

    assert (await handlers[SERVICE_ADB_COMMAND](_call({"command": "id"})))[
        "output"
    ] == "uid=0"
    await handlers[SERVICE_LAUNCH_APP](_call({"package": "pkg.a"}))
    await handlers[SERVICE_STOP_PROCESS](_call({"package": "pkg.a"}))
    await handlers[SERVICE_INSTALL_APK](_call({"path": "/tmp/a.apk"}))
    await handlers[SERVICE_UNINSTALL_APP](_call({"package": "pkg.a"}))
    await handlers[SERVICE_SET_TWEAK](_call({"key": "k", "value": "v"}))
    await handlers[SERVICE_DEBLOAT_PACKAGE](_call({"package": "pkg.bloat"}))
    await handlers[SERVICE_OPEN_CAMERA](_call({"camera_entity_id": "camera.front"}))
    await handlers[SERVICE_SEND_NOTIFICATION](_call({"message": "hello"}))
    await handlers[SERVICE_SEND_TEXT](_call({"text": "abc"}))
    await handlers[SERVICE_SEND_POINTER](_call({"payload": {"x": 10, "y": 20}}))
    await handlers[SERVICE_PUSH_WALLPAPERS](
        _call({"photos": ["https://example.invalid/w.jpg"]})
    )
    with patch(
        "custom_components.smarthome_launcher.services.async_save_synced_settings",
        AsyncMock(),
    ):
        await handlers[SERVICE_SYNC_SETTINGS](_call({"patch": {"a": 1}}))
    assert (await handlers[SERVICE_BACKUP_CONFIG](_call({})))["created_at"] == "now"
    await handlers[SERVICE_RESTORE_CONFIG](_call({"payload": {"a": 1}}))
    with patch(
        "custom_components.smarthome_launcher.services.build_briefing_context",
        return_value={"ok": True},
    ):
        assert (await handlers[SERVICE_GET_BRIEFING_CONTEXT](_call({}))) == {"ok": True}


@pytest.mark.asyncio
async def test_adb_and_remote_v2_transports(tmp_path: Path) -> None:
    from custom_components.smarthome_launcher.transport_adb import AdbTransport
    from custom_components.smarthome_launcher.transport_androidtv_remote import (
        AndroidTvRemoteTransport,
    )

    hass = MagicMock()
    hass.config.path = MagicMock(
        side_effect=lambda *parts: str(tmp_path.joinpath(*parts))
    )
    hass.async_add_executor_job = AsyncMock(side_effect=lambda fn, *a: fn(*a))
    adb = AdbTransport(hass, "192.0.2.30", 5555)
    assert adb.connected is False
    priv, pub = adb._key_paths()
    assert priv.endswith("adbkey") and pub.endswith("adbkey.pub")

    fake_dev = MagicMock()
    fake_dev.available = True
    fake_dev.connect = MagicMock()
    fake_dev.close = MagicMock()
    fake_dev.shell = MagicMock(return_value="ok\n")
    adb._device = fake_dev
    adb._connected = True
    assert adb.connected is True
    assert await adb.async_shell("id") == "ok\n"
    await adb.async_send_key("3")
    await adb.async_launch_app("pkg.tv")
    await adb.async_disconnect()
    assert adb.connected is False

    rt = AndroidTvRemoteTransport(hass, "192.0.2.31", device_id="tv-1")
    cert, key = rt._cert_paths()
    assert cert.endswith("tv-1_cert.pem") and key.endswith("tv-1_key.pem")
    assert rt.connected is False
    fake_remote = MagicMock()
    fake_remote.is_on = True
    fake_remote.current_app = "pkg.home"
    fake_remote.volume_info = {"level": 10, "max": 20, "muted": False}
    fake_remote.send_key_command = MagicMock()
    fake_remote.send_launch_app_command = MagicMock()
    fake_remote.disconnect = MagicMock()
    rt._remote = fake_remote
    rt._connected = True
    assert rt.connected is True
    await rt.async_send_key("HOME")
    await rt.async_launch_app("https://example.invalid")
    snap = rt.get_snapshot()
    assert snap["foreground_app"] == "pkg.home"
    await rt.async_disconnect()
    assert rt.connected is False
