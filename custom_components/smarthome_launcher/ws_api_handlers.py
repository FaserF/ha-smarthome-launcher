"""UI & panel WebSocket command handlers for Smart Home Launcher."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .ambient_api import async_build_ambient_snapshot
from .briefing import build_briefing_context
from .const import DATA_COORDINATOR_MAP, DOMAIN
from .exceptions import CannotConnect, InvalidAuth
from .handoff import (
    HANDOFF_PAYLOAD_SCHEMA,
    build_handoff_payload,
    resolve_media_hub_clients,
)
from .ws_sync import async_load_ambient_settings, async_save_ambient_settings


def _ws(schema: dict[Any, Any]) -> Any:
    return websocket_api.websocket_command(schema)


@_ws({vol.Required("type"): f"{DOMAIN}/devices_snapshot"})
@callback
def ws_devices_snapshot(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return UI snapshot of all configured Smart Home Launcher devices."""
    devices = []
    for coord in hass.data.get(DATA_COORDINATOR_MAP, {}).values():
        d = coord.data
        devices.append(
            {
                "entry_id": coord.config_entry.entry_id,
                "device_id": d.device_id,
                "device_name": d.device_name,
                "device_class": d.device_class,
                "online": d.online,
                "active_transport": d.active_transport,
                "launcher_version": d.launcher_version,
                "foreground_app": d.foreground_app,
                "active_profile_id": d.active_profile_id,
                "profiles": [
                    {"id": p.profile_id, "name": p.name, "child": p.child}
                    for p in d.profiles
                ],
                "themes": d.themes,
                "active_theme": d.active_theme,
                "home_banner_text": d.home_banner_text,
                "vitals": {
                    "cpu_percent": d.vitals.cpu_percent,
                    "ram_percent": d.vitals.ram_percent,
                    "storage_free_percent": d.vitals.storage_free_percent,
                    "net_rx_kbps": d.vitals.net_rx_kbps,
                    "net_tx_kbps": d.vitals.net_tx_kbps,
                    "local_adb_ready": d.vitals.local_adb_ready,
                    "accessibility_ready": d.vitals.accessibility_ready,
                },
                "updates": [
                    {
                        "id": u.item_id,
                        "name": u.name,
                        "source": u.source,
                        "package_name": u.package_name,
                        "installed_version": u.installed_version,
                        "latest_version": u.latest_version,
                        "update_available": u.update_available,
                        "in_progress": u.in_progress,
                        "progress": u.progress,
                        "phase": u.phase,
                        "status_message": u.status_message,
                        "install_method": u.install_method,
                        "last_error": u.last_error,
                        "release_summary": u.release_summary,
                        "release_url": u.release_url,
                        "last_checked": u.last_checked,
                    }
                    for u in d.updates.values()
                ],
            }
        )
    connection.send_result(msg["id"], {"ok": True, "devices": devices})


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/ambient_config",
        vol.Optional("settings"): dict,
    }
)
@websocket_api.async_response
async def ws_ambient_config(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Get or update generic ambient screensaver settings."""
    if "settings" in msg:
        updated = await async_save_ambient_settings(hass, msg["settings"])
        connection.send_result(msg["id"], {"ok": True, "settings": updated})
    else:
        current = await async_load_ambient_settings(hass)
        connection.send_result(msg["id"], {"ok": True, "settings": current})


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/ambient_snapshot",
        vol.Optional("device_id"): str,
        vol.Optional("entry_id"): str,
        vol.Optional("mode"): str,
    }
)
@websocket_api.async_response
async def ws_ambient_snapshot(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return SSoT ambient snapshot (dashboard config + entry media-player mapping)."""
    snapshot = await async_build_ambient_snapshot(
        hass,
        device_id=msg.get("device_id"),
        entry_id=msg.get("entry_id"),
        mode_override=msg.get("mode"),
    )
    connection.send_result(msg["id"], snapshot)


@_ws({vol.Required("type"): f"{DOMAIN}/ambient_payload"})
@websocket_api.async_response
async def ws_ambient_payload(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return generic ambient kiosk settings + HA-native briefing context."""
    settings = await async_load_ambient_settings(hass)
    first_coord = next(iter(hass.data.get(DATA_COORDINATOR_MAP, {}).values()), None)
    opts = dict(first_coord.config_entry.options) if first_coord else {}
    briefing = build_briefing_context(hass, opts)
    connection.send_result(
        msg["id"], {"ok": True, "settings": settings, "briefing": briefing}
    )


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/briefing_context",
        vol.Optional("entry_id"): str,
    }
)
@callback
def ws_briefing_context(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return generic HA-native briefing context."""
    coords = hass.data.get(DATA_COORDINATOR_MAP, {})
    coord = (
        coords.get(msg.get("entry_id"))
        if msg.get("entry_id")
        else next(iter(coords.values()), None)
    )
    opts = dict(coord.config_entry.options) if coord else {}
    connection.send_result(
        msg["id"], {"ok": True, "briefing": build_briefing_context(hass, opts)}
    )


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/device_action",
        vol.Required("entry_id"): str,
        vol.Required("action"): str,
        vol.Optional("data"): dict,
    }
)
@websocket_api.async_response
async def ws_device_action(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Execute panel quick actions against a device."""
    coord = hass.data.get(DATA_COORDINATOR_MAP, {}).get(msg["entry_id"])
    if coord is None:
        connection.send_error(msg["id"], "not_found", "Unknown device entry")
        return
    hub = coord.config_entry.runtime_data.hub
    action = msg["action"]
    data = msg.get("data") or {}
    if action == "key":
        await hub.async_send_key(str(data.get("key", "HOME")))
    elif action == "launch_app":
        await hub.async_launch_app(str(data["package"]))
    elif action == "check_updates":
        if hub.companion is None:
            connection.send_error(
                msg["id"], "companion_unavailable", "Companion API not configured"
            )
            return
        await hub.companion.async_check_updates()
        await coord.async_request_refresh()
    elif action == "install_update":
        if hub.companion is None:
            connection.send_error(
                msg["id"], "companion_unavailable", "Companion API not configured"
            )
            return
        item_id = data.get("id")
        if not item_id:
            connection.send_error(msg["id"], "missing_id", "Missing update item id")
            return
        resp = await hub.companion.async_install_update(
            str(item_id), data.get("version")
        )
        if resp.get("ok") is False:
            connection.send_error(
                msg["id"], "install_failed", str(resp.get("error") or "Install failed")
            )
            return
        await coord.async_request_refresh()
    elif action == "update_all":
        if hub.companion is None:
            connection.send_error(
                msg["id"], "companion_unavailable", "Companion API not configured"
            )
            return
        resp = await hub.companion.async_update_all()
        if resp.get("ok") is False:
            connection.send_error(
                msg["id"],
                "update_all_failed",
                str(resp.get("error") or "Update all failed"),
            )
            return
        await coord.async_request_refresh()
    elif action == "send_text":
        await hub.async_send_text(str(data.get("text", "")))
    else:
        connection.send_error(
            msg["id"], "invalid_action", f"Unsupported action: {action}"
        )
        return
    connection.send_result(msg["id"], {"ok": True})


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/handoff_targets",
        vol.Optional("entry_id"): str,
    }
)
@websocket_api.async_response
async def ws_handoff_targets(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return deduplicated universal handoff targets from Media Hub."""
    try:
        clients = resolve_media_hub_clients(hass, msg.get("entry_id"))
    except CannotConnect as exc:
        connection.send_error(msg["id"], "not_found", str(exc))
        return
    try:
        result = await clients[0].get_handoff_targets()
    except InvalidAuth as exc:
        connection.send_error(msg["id"], "unauthorized", str(exc))
        return
    except CannotConnect as exc:
        connection.send_error(msg["id"], "media_hub_error", str(exc))
        return
    response = result if "ok" in result else {"ok": True, **result}
    connection.send_result(msg["id"], response)


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/handoff_send",
        vol.Optional("entry_id"): str,
        vol.Required("payload"): HANDOFF_PAYLOAD_SCHEMA,
    }
)
@websocket_api.async_response
async def ws_handoff_send(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Dispatch a universal handoff payload via Media Hub."""
    try:
        clients = resolve_media_hub_clients(hass, msg.get("entry_id"))
    except CannotConnect as exc:
        connection.send_error(msg["id"], "not_found", str(exc))
        return
    payload = build_handoff_payload(dict(msg["payload"]))
    try:
        result = await clients[0].send_handoff(payload)
    except InvalidAuth as exc:
        connection.send_error(msg["id"], "unauthorized", str(exc))
        return
    except CannotConnect as exc:
        connection.send_error(msg["id"], "media_hub_error", str(exc))
        return
    response = result if "ok" in result else {"ok": True, **result}
    connection.send_result(msg["id"], response)


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/ambient_action",
        vol.Required("action"): str,
        vol.Optional("id"): str,
        vol.Optional("topic"): str,
        vol.Optional("duration_s"): int,
        vol.Optional("device_id"): str,
        vol.Optional("notice"): dict,
    }
)
@callback
def ws_ambient_action(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Bi-directional ambient inbox action (dismiss, snooze, upsert)."""
    from .ambient_inbox import (
        dismiss_ambient_notice,
        record_ambient_notice,
        snooze_ambient_topic,
    )

    action = str(msg["action"]).strip().lower()
    device_id = str(msg.get("device_id") or "").strip() or None
    if action == "dismiss":
        nid = str(msg.get("id") or "").strip()
        ok = dismiss_ambient_notice(hass, nid, device_id=device_id, broadcast=True)
        connection.send_result(msg["id"], {"ok": True, "dismissed": ok, "id": nid})
    elif action == "snooze":
        res = snooze_ambient_topic(
            hass,
            str(msg.get("topic") or "smarthome"),
            int(msg.get("duration_s") or 7200),
            device_id=device_id,
            broadcast=True,
        )
        connection.send_result(msg["id"], {"ok": True, **res})
    elif action == "upsert":
        rec = record_ambient_notice(hass, dict(msg.get("notice") or {}))
        connection.send_result(msg["id"], {"ok": True, "notice": rec})
    else:
        connection.send_error(msg["id"], "unknown_action", f"Unknown action: {action}")


from .remote_settings_relay import (
    async_fetch_remote_settings_schema,
    async_mutate_remote_setting,
    list_fleet_devices,
    register_ui_subscriber,
)


@_ws({vol.Required("type"): f"{DOMAIN}/ui_remote_settings_get", vol.Required("target_device_id"): str})
@websocket_api.async_response
async def ws_ui_remote_settings_get(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Fetch live remote settings schema for a device (UI / Web PWA)."""
    try:
        schema = await async_fetch_remote_settings_schema(hass, msg["target_device_id"])
        connection.send_result(msg["id"], {"ok": True, "schema": schema})
    except RuntimeError as err:
        connection.send_error(msg["id"], "device_unreachable", str(err))


@_ws(
    {
        vol.Required("type"): f"{DOMAIN}/ui_remote_settings_mutate",
        vol.Required("target_device_id"): str,
        vol.Required("mutation"): dict,
    }
)
@websocket_api.async_response
async def ws_ui_remote_settings_mutate(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Apply a live remote settings mutation on a target device (UI / Web PWA)."""
    res = await async_mutate_remote_setting(hass, msg["target_device_id"], msg["mutation"])
    connection.send_result(msg["id"], res)


@_ws({vol.Required("type"): f"{DOMAIN}/ui_remote_settings_subscribe"})
@callback
def ws_ui_remote_settings_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Subscribe a UI / Web PWA connection to live settings_schema_updated events."""
    cleanup = register_ui_subscriber(hass, connection, msg["id"])
    connection.subscriptions[msg["id"]] = cleanup
    connection.send_result(msg["id"], {"ok": True, "devices": list_fleet_devices(hass)})


from .ws_api_mesh import UI_MESH_WS_HANDLERS

UI_WS_HANDLERS = (
    ws_devices_snapshot,
    ws_ambient_config,
    ws_ambient_snapshot,
    ws_ambient_payload,
    ws_ambient_action,
    ws_briefing_context,
    ws_device_action,
    ws_handoff_targets,
    ws_handoff_send,
    ws_ui_remote_settings_get,
    ws_ui_remote_settings_mutate,
    ws_ui_remote_settings_subscribe,
    *UI_MESH_WS_HANDLERS,
)
