"""Service registration for Smart Home Launcher."""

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


def async_register_services(hass: HomeAssistant) -> None:
    """Register Smart Home Launcher services once per HA instance."""
    if hass.data.get(DATA_SERVICES_REGISTERED):
        return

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
        await coord.config_entry.runtime_data.hub.async_launch_app(call.data["package"])

    async def _handle_stop_process(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required to stop processes")
        await hub.companion.async_stop_process(call.data["package"])

    async def _handle_install_apk(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_INSTALL_APK)
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required to install APKs")
        await hub.companion.async_install_apk_from_url(call.data["path"])

    async def _handle_uninstall_app(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_UNINSTALL_APP)
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required to uninstall apps")
        await hub.companion.async_uninstall_app(call.data["package"])

    async def _handle_set_tweak(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required to apply tweaks")
        await hub.companion.async_set_tweak(call.data["key"], call.data["value"])

    async def _handle_debloat(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        _require_privileged(coord, SERVICE_DEBLOAT_PACKAGE)
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required for debloat")
        await hub.companion.async_debloat_package(
            call.data["package"], undo=bool(call.data.get("undo", False))
        )

    async def _handle_open_camera(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        async_send_device_command(
            hass,
            coord.data.device_id,
            "open_camera",
            {
                "camera_entity_id": call.data["camera_entity_id"],
                "title": call.data.get("title", ""),
            },
        )

    async def _handle_send_notification(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        extra = dict(call.data.get("data") or {})
        for k in ("image", "timeout", "persistent", "actions", "tag", "channel", "group", "color", "clickAction", "live_update", "escalation", "progress", "progress_max"):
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
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required for pointer events")
        await hub.companion.async_send_pointer(dict(call.data.get("payload", {})))

    async def _handle_push_wallpapers(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        async_send_device_command(
            hass,
            coord.data.device_id,
            "set_wallpapers",
            {
                "photos": list(call.data["photos"]),
                "replace": bool(call.data.get("replace", True)),
            },
        )

    async def _handle_sync_settings(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        patch = dict(call.data.get("patch", {}))
        await async_save_synced_settings(hass, coord.data.device_id, patch)
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is not None and patch:
            await hub.companion.async_apply_settings_patch(patch)

    async def _handle_backup_config(call: ServiceCall) -> ServiceResponse:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required for backup export")
        return await hub.companion.async_export_backup()

    async def _handle_restore_config(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call.data.get("entry_id"))
        hub = coord.config_entry.runtime_data.hub
        if hub.companion is None:
            raise CannotConnect("Companion transport required for backup restore")
        await hub.companion.async_restore_backup(dict(call.data.get("payload", {})))

    async def _handle_get_briefing_context(call: ServiceCall) -> ServiceResponse:
        coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
        entry_id = call.data.get("entry_id")
        coord = (
            coordinators.get(entry_id)
            if entry_id
            else next(iter(coordinators.values()), None)
        )
        opts = dict(coord.config_entry.options) if coord is not None else {}
        return build_briefing_context(hass, opts)

    base = {vol.Optional("entry_id"): cv.string}
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADB_COMMAND,
        _handle_adb_command,
        schema=vol.Schema({**base, vol.Required("command"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LAUNCH_APP,
        _handle_launch_app,
        schema=vol.Schema({**base, vol.Required("package"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_STOP_PROCESS,
        _handle_stop_process,
        schema=vol.Schema({**base, vol.Required("package"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_INSTALL_APK,
        _handle_install_apk,
        schema=vol.Schema({**base, vol.Required("path"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UNINSTALL_APP,
        _handle_uninstall_app,
        schema=vol.Schema({**base, vol.Required("package"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_TWEAK,
        _handle_set_tweak,
        schema=vol.Schema(
            {**base, vol.Required("key"): cv.string, vol.Required("value"): object}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DEBLOAT_PACKAGE,
        _handle_debloat,
        schema=vol.Schema(
            {
                **base,
                vol.Required("package"): cv.string,
                vol.Optional("undo", default=False): cv.boolean,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_OPEN_CAMERA,
        _handle_open_camera,
        schema=vol.Schema(
            {
                **base,
                vol.Required("camera_entity_id"): cv.entity_id,
                vol.Optional("title"): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_NOTIFICATION,
        _handle_send_notification,
        schema=vol.Schema(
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
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DOWNLOAD,
        _handle_download,
        schema=vol.Schema({**base, vol.Required("device_path"): cv.string, vol.Required("ha_path"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPLOAD,
        _handle_upload,
        schema=vol.Schema({**base, vol.Required("device_path"): cv.string, vol.Required("ha_path"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LEARN_SENDEVENT,
        _handle_learn_sendevent,
        schema=vol.Schema({**base, vol.Optional("duration_s", default=8): vol.All(int, vol.Range(min=2, max=15))}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_TEXT,
        _handle_send_text,
        schema=vol.Schema({**base, vol.Required("text"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_POINTER,
        _handle_send_pointer,
        schema=vol.Schema({**base, vol.Required("payload"): dict}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_PUSH_WALLPAPERS,
        _handle_push_wallpapers,
        schema=vol.Schema(
            {
                **base,
                vol.Required("photos"): list,
                vol.Optional("replace", default=True): cv.boolean,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SYNC_SETTINGS,
        _handle_sync_settings,
        schema=vol.Schema({**base, vol.Required("patch"): dict}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_BACKUP_CONFIG,
        _handle_backup_config,
        schema=vol.Schema(base),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESTORE_CONFIG,
        _handle_restore_config,
        schema=vol.Schema({**base, vol.Required("payload"): dict}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_BRIEFING_CONTEXT,
        _handle_get_briefing_context,
        schema=vol.Schema(base),
        supports_response=SupportsResponse.ONLY,
    )

    def _mh_clients() -> list[Any]:
        hubs = hass.data.get(DATA_MEDIA_HUB_MAP, {})
        return [
            c.client for c in hubs.values() if getattr(c, "client", None) is not None
        ]

    async def _handle_play_uri(call: ServiceCall) -> None:
        uri = str(call.data["uri"])
        for cli in _mh_clients():
            await cli.send_command("play", uri=uri)

    async def _handle_install_extension(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.install_extension(
                ext_id=call.data.get("extension_id"),
                url=call.data.get("url"),
            )

    async def _handle_create_together(call: ServiceCall) -> None:
        name = str(call.data.get("name") or "Listening Room")
        for cli in _mh_clients():
            await cli.create_together_room(name)

    async def _handle_join_together(call: ServiceCall) -> None:
        room_id = str(call.data["room_id"])
        for cli in _mh_clients():
            await cli.join_together_room(room_id)

    async def _handle_transfer_playlist(call: ServiceCall) -> None:
        name = str(call.data.get("name") or "Exported Playlist")
        tracks = list(call.data.get("tracks") or [])
        for cli in _mh_clients():
            await cli.export_m3u(name, tracks)

    hass.services.async_register(
        DOMAIN,
        SERVICE_PLAY_URI,
        _handle_play_uri,
        schema=vol.Schema({vol.Required("uri"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_PLAY_DEEP_LINK,
        _handle_play_uri,
        schema=vol.Schema({vol.Required("uri"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_INSTALL_EXTENSION,
        _handle_install_extension,
        schema=vol.Schema(
            {
                vol.Optional("extension_id"): cv.string,
                vol.Optional("url"): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_CREATE_TOGETHER_SESSION,
        _handle_create_together,
        schema=vol.Schema({vol.Optional("name", default="Listening Room"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_JOIN_TOGETHER_SESSION,
        _handle_join_together,
        schema=vol.Schema({vol.Required("room_id"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_TRANSFER_PLAYLIST,
        _handle_transfer_playlist,
        schema=vol.Schema(
            {
                vol.Optional("name", default="Exported Playlist"): cv.string,
                vol.Optional("tracks"): list,
            }
        ),
    )

    async def _handle_check_ext_updates(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.check_extension_updates()
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_update_all_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.update_all_extensions()
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_approve_ext_update(call: ServiceCall) -> None:
        ext_id = str(call.data["extension_id"])
        for cli in _mh_clients():
            await cli.approve_extension_update(ext_id)
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_toggle_ext(call: ServiceCall) -> None:
        ext_id = str(call.data["extension_id"])
        enabled = bool(call.data["enabled"])
        for cli in _mh_clients():
            await cli.toggle_extension(ext_id, enabled)
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_uninstall_ext(call: ServiceCall) -> None:
        ext_id = str(call.data["extension_id"])
        for cli in _mh_clients():
            await cli.uninstall_extension(ext_id)
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_update_all_device(call: ServiceCall) -> None:
        target = call.data.get("entry_id")
        coords = hass.data.get(DATA_COORDINATOR_MAP, {})
        targets = (
            [coords[target]] if target and target in coords else list(coords.values())
        )
        for coord in targets:
            comp = coord.config_entry.runtime_data.hub.companion
            if comp is not None:
                await comp.async_update_all()
                await coord.async_request_refresh()

    hass.services.async_register(
        DOMAIN,
        "check_extension_updates",
        _handle_check_ext_updates,
        schema=vol.Schema({}),
    )
    hass.services.async_register(
        DOMAIN, "update_all_extensions", _handle_update_all_ext, schema=vol.Schema({})
    )
    hass.services.async_register(
        DOMAIN,
        "approve_extension_update",
        _handle_approve_ext_update,
        schema=vol.Schema({vol.Required("extension_id"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        "toggle_extension",
        _handle_toggle_ext,
        schema=vol.Schema(
            {
                vol.Required("extension_id"): cv.string,
                vol.Required("enabled"): cv.boolean,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "uninstall_extension",
        _handle_uninstall_ext,
        schema=vol.Schema({vol.Required("extension_id"): cv.string}),
    )
    hass.services.async_register(
        DOMAIN,
        "update_all_device_updates",
        _handle_update_all_device,
        schema=vol.Schema({vol.Optional("entry_id"): cv.string}),
    )
    async_register_handoff_services(hass)
    hass.data[DATA_SERVICES_REGISTERED] = True
