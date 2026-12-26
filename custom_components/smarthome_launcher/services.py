"""Service registration for Smart Home Launcher (Android + Windows Companion v2)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers import config_validation as cv

from .briefing import build_briefing_context
from .const import (
    CONF_ALLOW_PRIVILEGED_ACTIONS,
    DATA_COORDINATOR_MAP,
    DATA_MEDIA_HUB_MAP,
    DATA_SERVICES_REGISTERED,
    DOMAIN,
    SERVICE_ADB_COMMAND,
    SERVICE_BACKUP_CONFIG,
    SERVICE_CREATE_TOGETHER_SESSION,
    SERVICE_DEBLOAT_PACKAGE,
    SERVICE_DOWNLOAD,
    SERVICE_GET_BRIEFING_CONTEXT,
    SERVICE_INSTALL_APK,
    SERVICE_INSTALL_EXTENSION,
    SERVICE_JOIN_TOGETHER_SESSION,
    SERVICE_LAUNCH_APP,
    SERVICE_LEARN_SENDEVENT,
    SERVICE_OPEN_CAMERA,
    SERVICE_PLAY_DEEP_LINK,
    SERVICE_PLAY_URI,
    SERVICE_PUSH_WALLPAPERS,
    SERVICE_RESTORE_CONFIG,
    SERVICE_SEND_NOTIFICATION,
    SERVICE_SEND_POINTER,
    SERVICE_SEND_TEXT,
    SERVICE_SET_TWEAK,
    SERVICE_STOP_PROCESS,
    SERVICE_SYNC_SETTINGS,
    SERVICE_TRANSFER_PLAYLIST,
    SERVICE_UNINSTALL_APP,
    SERVICE_UPLOAD,
)
from .exceptions import CannotConnect, PrivilegedActionDisabled
from .handoff import async_register_handoff_services
from .notify import build_notify_payload
from .ws_api import async_send_device_command
from .ws_sync import async_save_synced_settings

_LOGGER = logging.getLogger(__name__)
_NAMED_KEYS = frozenset(
    {
        "POWER", "SLEEP", "WAKEUP", "HOME", "BACK", "MENU", "CENTER",
        "UP", "DOWN", "LEFT", "RIGHT", "DPAD_UP", "DPAD_DOWN",
        "DPAD_LEFT", "DPAD_RIGHT", "DPAD_CENTER", "ENTER",
        "VOLUME_UP", "VOLUME_DOWN", "MUTE", "VOLUME_MUTE",
        "MEDIA_PLAY", "MEDIA_PAUSE", "MEDIA_PLAY_PAUSE", "MEDIA_STOP",
        "MEDIA_NEXT", "MEDIA_PREVIOUS", "SETTINGS",
    }
)


def _resolve_coordinator(hass: HomeAssistant, entry_id: str | None) -> Any:
    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    if entry_id and entry_id in coordinators:
        return coordinators[entry_id]
    if coordinators:
        return next(iter(coordinators.values()))
    raise CannotConnect("No Smart Home Launcher device configured")


def _require_privileged(coord: Any, action: str) -> None:
    if not bool(coord.config_entry.options.get(CONF_ALLOW_PRIVILEGED_ACTIONS, False)):
        raise PrivilegedActionDisabled(
            f"Action '{action}' requires 'Allow privileged ADB/device management' in options"
        )


def _require_companion(coord: Any, action: str) -> Any:
    hub = coord.config_entry.runtime_data.hub
    if hub.companion is None:
        raise CannotConnect(f"Companion transport required for {action}")
    return hub.companion


def async_register_services(hass: HomeAssistant) -> None:
    """Register Smart Home Launcher services once per HA instance."""
    if hass.data.get(DATA_SERVICES_REGISTERED):
        return

    base = {vol.Optional("entry_id"): cv.string}

    def _reg(
        name: str,
        handler: Any,
        schema: dict[Any, Any],
        *,
        supports_response: SupportsResponse = SupportsResponse.NONE,
    ) -> None:
        hass.services.async_register(
            DOMAIN,
            name,
            handler,
            schema=vol.Schema(schema),
            supports_response=supports_response,
        )

    async def _handle_adb_command(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        cmd = str(call.data["command"]).strip()
        if cmd.upper() in _NAMED_KEYS:
            transport = await coord.config_entry.runtime_data.hub.async_send_key(cmd.upper())
            return {"output": f"sent key {cmd.upper()} via {transport}"}
        _require_privileged(coord, SERVICE_ADB_COMMAND)
        output = await coord.config_entry.runtime_data.hub.async_shell(cmd)
        hass.bus.async_fire(
            f"{DOMAIN}_adb_response",
            {"device_id": coord.data.device_id, "command": cmd, "output": output},
        )
        return {"output": output}

    async def _handle_download(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_DOWNLOAD)
        ha_path = str(call.data["ha_path"])
        if not hass.config.is_allowed_path(ha_path):
            raise PrivilegedActionDisabled(f"HA path not in allowlist_external_dirs: {ha_path}")
        blob = await coord.config_entry.runtime_data.hub.async_download_file(str(call.data["device_path"]))
        await hass.async_add_executor_job(Path(ha_path).write_bytes, blob)
        return {"bytes": len(blob), "ha_path": ha_path}

    async def _handle_upload(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_UPLOAD)
        ha_path = str(call.data["ha_path"])
        if not hass.config.is_allowed_path(ha_path):
            raise PrivilegedActionDisabled(f"HA path not in allowlist_external_dirs: {ha_path}")
        blob = await hass.async_add_executor_job(Path(ha_path).read_bytes)
        res = await coord.config_entry.runtime_data.hub.async_upload_file(str(call.data["device_path"]), blob)
        return {"bytes": len(blob), "result": res}

    async def _handle_learn_sendevent(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_LEARN_SENDEVENT)
        res = await coord.config_entry.runtime_data.hub.async_learn_sendevent(int(call.data.get("duration_s", 8)))
        hass.bus.async_fire(f"{DOMAIN}_learn_sendevent", {"device_id": coord.data.device_id, **res})
        return res

    async def _handle_launch_app(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        target = str(call.data.get("package") or call.data.get("target") or "").strip()
        if not target:
            raise vol.Invalid("Provide either 'package' or 'target'")
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is not None and call.data.get("target") and not call.data.get("package"):
            await hub.companion.launch_app(target)
            return
        await hub.async_launch_app(target)

    async def _handle_stop_process(call: ServiceCall) -> None:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "stop processes")
        await comp.async_stop_process(call.data["package"])

    async def _handle_install_apk(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_INSTALL_APK)
        await _require_companion(coord, "install APKs").async_install_apk_from_url(call.data["path"])

    async def _handle_uninstall_app(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_UNINSTALL_APP)
        await _require_companion(coord, "uninstall apps").async_uninstall_app(call.data["package"])

    async def _handle_set_tweak(call: ServiceCall) -> None:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "apply tweaks")
        await comp.async_set_tweak(call.data["key"], call.data["value"])

    async def _handle_debloat(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_DEBLOAT_PACKAGE)
        await _require_companion(coord, "debloat").async_debloat_package(
            call.data["package"], undo=bool(call.data.get("undo", False))
        )

    async def _handle_open_camera(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        async_send_device_command(
            hass,
            coord.data.device_id,
            "open_camera",
            {"camera_entity_id": call.data["camera_entity_id"], "title": call.data.get("title", "")},
        )

    async def _handle_send_notification(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        extra = dict(call.data.get("data") or {})
        for k in (
            "image", "timeout", "persistent", "actions", "tag", "channel", "group",
            "color", "clickAction", "live_update", "escalation", "progress", "progress_max",
        ):
            if call.data.get(k) is not None and k not in extra:
                extra[k] = call.data[k]
        payload = build_notify_payload(
            str(call.data["message"]),
            call.data.get("title"),
            topic=str(extra.get("topic") or "smarthome"),
            actions=extra.get("actions"),
            extra=extra,
        )
        async_send_device_command(hass, coord.data.device_id, "notify", payload)

    async def _handle_send_text(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        await coord.config_entry.runtime_data.hub.async_send_text(call.data["text"])

    async def _handle_send_pointer(call: ServiceCall) -> None:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "pointer events")
        await comp.async_send_pointer(dict(call.data.get("payload", {})))

    async def _handle_push_wallpapers(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        async_send_device_command(
            hass,
            coord.data.device_id,
            "set_wallpapers",
            {"photos": list(call.data["photos"]), "replace": bool(call.data.get("replace", True))},
        )

    async def _handle_sync_settings(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        patch = dict(call.data.get("patch", {}))
        await async_save_synced_settings(hass, coord.data.device_id, patch)
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is not None and patch:
            await hub.companion.async_apply_settings_patch(patch)

    async def _handle_backup_config(call: ServiceCall) -> ServiceResponse:
        return await _require_companion(
            _resolve_coordinator(hass, call.data.get("entry_id")), "backup export"
        ).async_export_backup()

    async def _handle_restore_config(call: ServiceCall) -> None:
        await _require_companion(
            _resolve_coordinator(hass, call.data.get("entry_id")), "backup restore"
        ).async_restore_backup(dict(call.data.get("payload", {})))

    async def _handle_get_briefing_context(call: ServiceCall) -> ServiceResponse:
        coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
        entry_id = call.data.get("entry_id")
        coord = coordinators.get(entry_id) if entry_id else next(iter(coordinators.values()), None)
        return build_briefing_context(hass, dict(coord.config_entry.options) if coord is not None else {})

    # --- Windows Desktop Companion v2 services ---

    async def _handle_run_powershell(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "run_powershell")
        return await comp.run_shell(
            str(call.data["command"]),
            shell="powershell",
            timeout_seconds=int(call.data.get("timeout_seconds", 30)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_run_shell(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "run_shell")
        return await comp.run_shell(
            str(call.data["command"]),
            shell=str(call.data.get("shell", "shell")),
            timeout_seconds=int(call.data.get("timeout_seconds", 30)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_window_action(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "window_action")
        action = str(call.data["action"]).lower()
        if action == "list":
            return {"windows": await comp.list_windows()}
        return await comp.window_action(
            action,
            target=call.data.get("target"),
            x=call.data.get("x"),
            y=call.data.get("y"),
            width=call.data.get("width"),
            height=call.data.get("height"),
        )

    async def _handle_process_action(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "process_action")
        action = str(call.data["action"]).lower()
        if action == "list":
            return {"processes": await comp.list_processes()}
        if call.data.get("pid") is None:
            raise vol.Invalid("'pid' is required when action is 'kill'")
        return await comp.kill_process(
            int(call.data["pid"]),
            force=bool(call.data.get("force", False)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_file_list(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "file_list")
        return await comp.file_list(str(call.data["path"]))

    async def _handle_file_read(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "file_read")
        return await comp.file_read(str(call.data["path"]))

    async def _handle_file_write(call: ServiceCall) -> ServiceResponse:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "file_write")
        return await comp.file_write(
            str(call.data["path"]),
            str(call.data["content"]),
            overwrite=bool(call.data.get("overwrite", True)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_send_input(call: ServiceCall) -> None:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "send_input")
        await comp.send_remote_input(
            str(call.data["action"]),
            dict(call.data.get("params") or {}),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_set_clipboard(call: ServiceCall) -> None:
        comp = _require_companion(_resolve_coordinator(hass, call.data.get("entry_id")), "set_clipboard")
        await comp.set_clipboard(str(call.data["text"]))

    _reg(SERVICE_ADB_COMMAND, _handle_adb_command, {**base, vol.Required("command"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg(SERVICE_LAUNCH_APP, _handle_launch_app, {**base, vol.Optional("package"): cv.string, vol.Optional("target"): cv.string})
    _reg(SERVICE_STOP_PROCESS, _handle_stop_process, {**base, vol.Required("package"): cv.string})
    _reg(SERVICE_INSTALL_APK, _handle_install_apk, {**base, vol.Required("path"): cv.string})
    _reg(SERVICE_UNINSTALL_APP, _handle_uninstall_app, {**base, vol.Required("package"): cv.string})
    _reg(SERVICE_SET_TWEAK, _handle_set_tweak, {**base, vol.Required("key"): cv.string, vol.Required("value"): object})
    _reg(SERVICE_DEBLOAT_PACKAGE, _handle_debloat, {**base, vol.Required("package"): cv.string, vol.Optional("undo", default=False): cv.boolean})
    _reg(SERVICE_OPEN_CAMERA, _handle_open_camera, {**base, vol.Required("camera_entity_id"): cv.entity_id, vol.Optional("title"): cv.string})
    _reg(
        SERVICE_SEND_NOTIFICATION,
        _handle_send_notification,
        {
            **base,
            vol.Optional("title"): cv.string,
            vol.Required("message"): cv.string,
            vol.Optional("image"): cv.string,
            vol.Optional("timeout"): vol.All(int, vol.Range(min=0, max=120)),
            vol.Optional("persistent", default=False): cv.boolean,
            vol.Optional("actions"): list,
            vol.Optional("tag"): cv.string,
            vol.Optional("channel"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("color"): cv.string,
            vol.Optional("clickAction"): cv.string,
            vol.Optional("progress"): int,
            vol.Optional("progress_max"): int,
            vol.Optional("live_update"): dict,
            vol.Optional("escalation"): dict,
            vol.Optional("data"): dict,
        },
    )
    _reg(SERVICE_DOWNLOAD, _handle_download, {**base, vol.Required("device_path"): cv.string, vol.Required("ha_path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg(SERVICE_UPLOAD, _handle_upload, {**base, vol.Required("device_path"): cv.string, vol.Required("ha_path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg(SERVICE_LEARN_SENDEVENT, _handle_learn_sendevent, {**base, vol.Optional("duration_s", default=8): vol.All(int, vol.Range(min=2, max=15))}, supports_response=SupportsResponse.OPTIONAL)
    _reg(SERVICE_SEND_TEXT, _handle_send_text, {**base, vol.Required("text"): cv.string})
    _reg(SERVICE_SEND_POINTER, _handle_send_pointer, {**base, vol.Required("payload"): dict})
    _reg(SERVICE_PUSH_WALLPAPERS, _handle_push_wallpapers, {**base, vol.Required("photos"): list, vol.Optional("replace", default=True): cv.boolean})
    _reg(SERVICE_SYNC_SETTINGS, _handle_sync_settings, {**base, vol.Required("patch"): dict})
    _reg(SERVICE_BACKUP_CONFIG, _handle_backup_config, base, supports_response=SupportsResponse.OPTIONAL)
    _reg(SERVICE_RESTORE_CONFIG, _handle_restore_config, {**base, vol.Required("payload"): dict})
    _reg(SERVICE_GET_BRIEFING_CONTEXT, _handle_get_briefing_context, base, supports_response=SupportsResponse.ONLY)

    _shell_schema = {
        **base,
        vol.Required("command"): cv.string,
        vol.Optional("timeout_seconds", default=30): vol.All(int, vol.Range(min=1, max=600)),
        vol.Optional("telegram_approved", default=False): cv.boolean,
    }
    _reg("run_powershell", _handle_run_powershell, _shell_schema, supports_response=SupportsResponse.OPTIONAL)
    _reg("run_shell", _handle_run_shell, {**_shell_schema, vol.Optional("shell", default="shell"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg(
        "window_action", _handle_window_action,
        {**base, vol.Required("action"): cv.string, vol.Optional("target"): cv.string, vol.Optional("x"): int, vol.Optional("y"): int, vol.Optional("width"): int, vol.Optional("height"): int},
        supports_response=SupportsResponse.OPTIONAL,
    )
    _reg(
        "process_action", _handle_process_action,
        {**base, vol.Required("action"): cv.string, vol.Optional("pid"): int, vol.Optional("force", default=False): cv.boolean, vol.Optional("telegram_approved", default=False): cv.boolean},
        supports_response=SupportsResponse.OPTIONAL,
    )
    _reg("file_list", _handle_file_list, {**base, vol.Required("path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg("file_read", _handle_file_read, {**base, vol.Required("path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg(
        "file_write", _handle_file_write,
        {**base, vol.Required("path"): cv.string, vol.Required("content"): cv.string, vol.Optional("overwrite", default=True): cv.boolean, vol.Optional("telegram_approved", default=False): cv.boolean},
        supports_response=SupportsResponse.OPTIONAL,
    )
    _reg(
        "send_input", _handle_send_input,
        {**base, vol.Required("action"): cv.string, vol.Optional("params"): dict, vol.Optional("telegram_approved", default=False): cv.boolean},
    )
    _reg("set_clipboard", _handle_set_clipboard, {**base, vol.Required("text"): cv.string})

    def _mh_clients() -> list[Any]:
        return [c.client for c in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values() if getattr(c, "client", None) is not None]

    async def _refresh_mh() -> None:
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_play_uri(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.send_command("play", uri=str(call.data["uri"]))

    async def _handle_install_extension(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.install_extension(ext_id=call.data.get("extension_id"), url=call.data.get("url"))

    async def _handle_create_together(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.create_together_room(str(call.data.get("name") or "Listening Room"))

    async def _handle_join_together(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.join_together_room(str(call.data["room_id"]))

    async def _handle_transfer_playlist(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.export_m3u(str(call.data.get("name") or "Exported Playlist"), list(call.data.get("tracks") or []))

    async def _handle_check_ext_updates(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.check_extension_updates()
        await _refresh_mh()

    async def _handle_update_all_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.update_all_extensions()
        await _refresh_mh()

    async def _handle_approve_ext_update(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.approve_extension_update(str(call.data["extension_id"]))
        await _refresh_mh()

    async def _handle_toggle_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.toggle_extension(str(call.data["extension_id"]), bool(call.data["enabled"]))
        await _refresh_mh()

    async def _handle_uninstall_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.uninstall_extension(str(call.data["extension_id"]))
        await _refresh_mh()

    async def _handle_update_all_device(call: ServiceCall) -> None:
        target = call.data.get("entry_id")
        coords = hass.data.get(DATA_COORDINATOR_MAP, {})
        targets = [coords[target]] if target and target in coords else list(coords.values())
        for coord in targets:
            comp = coord.config_entry.runtime_data.hub.companion
            if comp is not None:
                await comp.async_update_all()
                await coord.async_request_refresh()

    async def _handle_tcl_audio_only(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        comp = _require_companion(coord, "tcl_audio_only")
        enabled = call.data.get("enabled")
        res = await comp.async_set_tcl_audio_only(None if enabled is None else bool(enabled))
        await coord.async_request_refresh()
        return res

    async def _handle_tcl_audio_output(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        comp = _require_companion(coord, "tcl_audio_output")
        res = await comp.async_set_tcl_audio_output(str(call.data["output"]))
        await coord.async_request_refresh()
        return res

    async def _handle_open_tcl_settings(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        comp = _require_companion(coord, "open_tcl_settings")
        return await comp.async_open_tcl_settings(str(call.data.get("section", "main")))

    async def _handle_tcl_audit(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        comp = _require_companion(coord, "tcl_audit")
        return await comp.async_get_tcl_audit()

    async def _handle_tcl_optimize(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        comp = _require_companion(coord, "tcl_optimize")
        return await comp.async_apply_tcl_optimization(str(call.data.get("id", "all")))

    _reg("tcl_audio_only", _handle_tcl_audio_only, {**base, vol.Optional("enabled"): cv.boolean}, supports_response=SupportsResponse.OPTIONAL)
    _reg("tcl_audio_output", _handle_tcl_audio_output, {**base, vol.Required("output"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg("open_tcl_settings", _handle_open_tcl_settings, {**base, vol.Optional("section", default="main"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    _reg("tcl_audit", _handle_tcl_audit, base, supports_response=SupportsResponse.OPTIONAL)
    _reg("tcl_optimize", _handle_tcl_optimize, {**base, vol.Optional("id", default="all"): cv.string}, supports_response=SupportsResponse.OPTIONAL)

    _reg(SERVICE_PLAY_URI, _handle_play_uri, {vol.Required("uri"): cv.string})
    _reg(SERVICE_PLAY_DEEP_LINK, _handle_play_uri, {vol.Required("uri"): cv.string})
    _reg(SERVICE_INSTALL_EXTENSION, _handle_install_extension, {vol.Optional("extension_id"): cv.string, vol.Optional("url"): cv.string})
    _reg(SERVICE_CREATE_TOGETHER_SESSION, _handle_create_together, {vol.Optional("name", default="Listening Room"): cv.string})
    _reg(SERVICE_JOIN_TOGETHER_SESSION, _handle_join_together, {vol.Required("room_id"): cv.string})
    _reg(SERVICE_TRANSFER_PLAYLIST, _handle_transfer_playlist, {vol.Optional("name", default="Exported Playlist"): cv.string, vol.Optional("tracks"): list})
    _reg("check_extension_updates", _handle_check_ext_updates, {})
    _reg("update_all_extensions", _handle_update_all_ext, {})
    _reg("approve_extension_update", _handle_approve_ext_update, {vol.Required("extension_id"): cv.string})
    _reg("toggle_extension", _handle_toggle_ext, {vol.Required("extension_id"): cv.string, vol.Required("enabled"): cv.boolean})
    _reg("uninstall_extension", _handle_uninstall_ext, {vol.Required("extension_id"): cv.string})
    _reg("update_all_device_updates", _handle_update_all_device, base)
    async_register_handoff_services(hass)
    hass.data[DATA_SERVICES_REGISTERED] = True
