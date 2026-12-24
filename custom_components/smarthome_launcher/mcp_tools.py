"""MCP tool definitions for Smart Home Launcher (/api/smarthome_launcher/mcp)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import (
    DATA_COORDINATOR_MAP,
    DOMAIN,
    SERVICE_ADB_COMMAND,
    SERVICE_LAUNCH_APP,
    SERVICE_OPEN_CAMERA,
    SERVICE_SEND_NOTIFICATION,
    SERVICE_SET_TWEAK,
    SERVICE_STOP_PROCESS,
)

try:
    from faserf_ha_templates.mcp_core import McpServerCore  # type: ignore[import-not-found]
except ImportError:
    from .mcp_core import McpServerCore

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def _iter_devices(
    hass: HomeAssistant, device_filter: str | None = None
) -> list[tuple[str, Any]]:
    coordinators: dict[str, Any] = hass.data.get(DATA_COORDINATOR_MAP, {})
    target = (device_filter or "").strip().lower()
    out: list[tuple[str, Any]] = []
    for eid, coord in coordinators.items():
        if not target:
            out.append((eid, coord))
            continue
        entry = getattr(coord, "config_entry", None)
        dname = str(
            (getattr(entry, "data", {}) or {}).get("device_name")
            or getattr(entry, "title", "")
        ).lower()
        did = str((getattr(entry, "data", {}) or {}).get("device_id") or eid).lower()
        if target in {eid.lower(), did, dname} or target in dname:
            out.append((eid, coord))
    return out


def _resolve_entry_id(hass: HomeAssistant, device_filter: str | None) -> str | None:
    found = _iter_devices(hass, device_filter)
    return found[0][0] if found else None


def build_launcher_mcp_core(hass: HomeAssistant) -> McpServerCore:
    """Create and populate the Smart Home Launcher McpServerCore."""
    core = McpServerCore(
        server_name="smarthome-launcher",
        server_version="1.0.0",
        instructions=(
            "Smart Home Launcher MCP server: list TV/mobile/desktop devices, launch or stop apps, "
            "send remote keys, control media/ambilight/briefing, open cameras, send notifications, "
            "apply tweaks, and execute gated ADB commands."
        ),
    )

    @core.tool(
        "launcher_list_devices",
        "List all Smart Home Launcher devices (TV, phone, desktop) with online state, foreground app, and transport.",
        {"type": "object", "properties": {"device": {"type": "string"}}},
        read_only=True,
        category="devices",
    )
    async def _list_devices(args: dict[str, Any]) -> dict[str, Any]:
        devices: list[dict[str, Any]] = []
        for eid, coord in _iter_devices(hass, args.get("device")):
            entry = coord.config_entry
            d = coord.data
            is_dict = isinstance(d, dict)

            def _field(
                key: str, default: Any = None, _d: Any = d, _is_dict: bool = is_dict
            ) -> Any:
                if _d is None:
                    return default
                return _d.get(key, default) if _is_dict else getattr(_d, key, default)

            devices.append(
                {
                    "entry_id": eid,
                    "device_id": entry.data.get("device_id", eid),
                    "name": entry.data.get("device_name") or entry.title,
                    "device_class": entry.data.get("device_class"),
                    "online": bool(_field("online", coord.last_update_success)),
                    "screen_on": _field("screen_on"),
                    "foreground_app": _field("foreground_app"),
                    "media_playing": _field("media_playing"),
                    "active_transport": _field("active_transport"),
                    "pending_updates": _field("pending_updates"),
                    "privileged_actions": bool(
                        entry.options.get("allow_privileged_actions", False)
                    ),
                }
            )
        return {"count": len(devices), "devices": devices}

    @core.tool(
        "launcher_launch_app",
        "Launch an installed app by package name on a Smart Home Launcher device.",
        {
            "type": "object",
            "properties": {"device": {"type": "string"}, "package": {"type": "string"}},
            "required": ["package"],
        },
        read_only=False,
        category="apps",
    )
    async def _launch_app(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"package": str(args["package"])}
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(
            DOMAIN, SERVICE_LAUNCH_APP, payload, blocking=True
        )
        return {"ok": True, **payload}

    @core.tool(
        "launcher_stop_app",
        "Force-stop a running app package via Companion transport.",
        {
            "type": "object",
            "properties": {"device": {"type": "string"}, "package": {"type": "string"}},
            "required": ["package"],
        },
        read_only=False,
        category="apps",
    )
    async def _stop_app(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"package": str(args["package"])}
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(
            DOMAIN, SERVICE_STOP_PROCESS, payload, blocking=True
        )
        return {"ok": True, **payload}

    @core.tool(
        "launcher_send_remote_key",
        "Send a remote control keycode (e.g. DPAD_UP, HOME, BACK, ENTER, PLAY_PAUSE, VOLUME_UP).",
        {
            "type": "object",
            "properties": {"device": {"type": "string"}, "key": {"type": "string"}},
            "required": ["key"],
        },
        read_only=False,
        category="remote",
    )
    async def _send_key(args: dict[str, Any]) -> dict[str, Any]:
        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        await coord.config_entry.runtime_data.hub.async_send_key(str(args["key"]))
        return {"ok": True, "entry_id": eid, "key": str(args["key"])}

    @core.tool(
        "launcher_media_control",
        "Send a media action (play|pause|stop|next|previous|volume_up|volume_down|mute) to a launcher device.",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "action": {
                    "type": "string",
                    "enum": [
                        "play",
                        "pause",
                        "stop",
                        "next",
                        "previous",
                        "volume_up",
                        "volume_down",
                        "mute",
                    ],
                },
            },
            "required": ["action"],
        },
        read_only=False,
        category="media",
    )
    async def _media_ctrl(args: dict[str, Any]) -> dict[str, Any]:
        key_map = {
            "play": "MEDIA_PLAY",
            "pause": "MEDIA_PAUSE",
            "stop": "MEDIA_STOP",
            "next": "MEDIA_NEXT",
            "previous": "MEDIA_PREVIOUS",
            "volume_up": "VOLUME_UP",
            "volume_down": "VOLUME_DOWN",
            "mute": "VOLUME_MUTE",
        }
        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        action = str(args["action"])
        await coord.config_entry.runtime_data.hub.async_send_key(key_map[action])
        return {"ok": True, "entry_id": eid, "action": action}

    @core.tool(
        "launcher_send_notification",
        "Display a toast/overlay notification on a Smart Home Launcher device.",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "title": {"type": "string"},
                "message": {"type": "string"},
                "timeout": {"type": "integer"},
            },
            "required": ["message"],
        },
        read_only=False,
        category="notifications",
    )
    async def _notify(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"message": str(args["message"])}
        if args.get("title"):
            payload["title"] = str(args["title"])
        if args.get("timeout") is not None:
            payload["timeout"] = int(args["timeout"])
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(
            DOMAIN, SERVICE_SEND_NOTIFICATION, payload, blocking=True
        )
        return {"ok": True, **payload}

    @core.tool(
        "launcher_open_camera",
        "Open a Home Assistant camera overlay on the launcher screen.",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "camera_entity_id": {"type": "string"},
                "title": {"type": "string"},
            },
            "required": ["camera_entity_id"],
        },
        read_only=False,
        category="overlay",
    )
    async def _open_camera(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"camera_entity_id": str(args["camera_entity_id"])}
        if args.get("title"):
            payload["title"] = str(args["title"])
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(
            DOMAIN, SERVICE_OPEN_CAMERA, payload, blocking=True
        )
        return {"ok": True, **payload}

    @core.tool(
        "launcher_trigger_briefing",
        "Fetch briefing context (weather, warnings, energy, calendar, media, transit) for a device.",
        {"type": "object", "properties": {"device": {"type": "string"}}},
        read_only=True,
        category="briefing",
    )
    async def _briefing(args: dict[str, Any]) -> dict[str, Any]:
        from .briefing import build_briefing_context

        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        return {
            "ok": True,
            "entry_id": eid,
            "briefing": build_briefing_context(hass, dict(coord.config_entry.options)),
        }

    @core.tool(
        "launcher_check_updates",
        "Trigger a Store & OS update check on a Smart Home Launcher device.",
        {"type": "object", "properties": {"device": {"type": "string"}}},
        read_only=False,
        category="updates",
    )
    async def _check_updates(args: dict[str, Any]) -> dict[str, Any]:
        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        companion = coord.config_entry.runtime_data.hub.companion
        if companion is None:
            return {"ok": False, "error": "companion_unavailable"}
        await companion.async_check_updates()
        await coord.async_request_refresh()
        return {"ok": True, "entry_id": eid}

    @core.tool(
        "launcher_install_update",
        "Install a pending update (or 'all') on a Smart Home Launcher device.",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "item_id": {"type": "string"},
                "version": {"type": "string"},
            },
            "required": ["item_id"],
        },
        read_only=False,
        category="updates",
    )
    async def _install_update(args: dict[str, Any]) -> dict[str, Any]:
        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        companion = coord.config_entry.runtime_data.hub.companion
        if companion is None:
            return {"ok": False, "error": "companion_unavailable"}
        resp = await companion.async_install_update(
            str(args["item_id"]), args.get("version")
        )
        await coord.async_request_refresh()
        return {"ok": resp.get("ok", True), "entry_id": eid, "result": resp}

    @core.tool(
        "launcher_install_apk",
        "Install an APK by local path or HTTP(S) URL on a Smart Home Launcher device (requires allow_privileged_actions).",
        {
            "type": "object",
            "properties": {"device": {"type": "string"}, "url": {"type": "string"}},
            "required": ["url"],
        },
        read_only=False,
        category="apps",
    )
    async def _install_apk(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"url": str(args["url"])}
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(DOMAIN, "install_apk", payload, blocking=True)
        return {"ok": True, **payload}

    @core.tool(
        "launcher_ambilight_control",
        "Toggle or restore native Ambilight light sync for a device.",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "enabled": {"type": "boolean"},
            },
            "required": ["enabled"],
        },
        read_only=False,
        category="ambilight",
    )
    async def _ambilight(args: dict[str, Any]) -> dict[str, Any]:
        found = _iter_devices(hass, args.get("device"))
        if not found:
            return {"ok": False, "error": "device_not_found"}
        eid, coord = found[0]
        amb = getattr(coord.config_entry.runtime_data, "ambilight", None)
        if amb is None:
            return {"ok": False, "error": "ambilight_unavailable"}
        enabled = bool(args["enabled"])
        if not enabled:
            await amb.async_restore_lights()
        return {"ok": True, "entry_id": eid, "enabled": enabled}

    @core.tool(
        "launcher_set_tweak",
        "Apply a Companion tweak (private_dns, animation_scale, clear_caches).",
        {
            "type": "object",
            "properties": {
                "device": {"type": "string"},
                "key": {"type": "string"},
                "value": {},
            },
            "required": ["key", "value"],
        },
        read_only=False,
        category="device",
    )
    async def _set_tweak(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"key": str(args["key"]), "value": args["value"]}
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        await hass.services.async_call(
            DOMAIN, SERVICE_SET_TWEAK, payload, blocking=True
        )
        return {"ok": True, **payload}

    @core.tool(
        "launcher_adb_command",
        "Run a raw ADB shell command on a device (requires allow_privileged_actions enabled on that device).",
        {
            "type": "object",
            "properties": {"device": {"type": "string"}, "command": {"type": "string"}},
            "required": ["command"],
        },
        read_only=False,
        category="adb",
    )
    async def _adb(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"command": str(args["command"])}
        eid = _resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, SERVICE_ADB_COMMAND, payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}

    return core
