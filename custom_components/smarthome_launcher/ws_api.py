"""Unified Home Assistant WebSocket API (smarthome_launcher/* + flick_tv/* alias)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .auth_manager import verify_device_secret
from .briefing import build_briefing_context
from .const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_SECRET,
    CONF_SYNC_ENTITY_ALLOWLIST,
    DATA_ACTIVE_WS_SESSIONS,
    DATA_COORDINATOR_MAP,
    DATA_PENDING_NOTIFICATIONS,
    DATA_WS_REGISTERED,
    DOMAIN,
    EVENT_NOTIFICATION_ACTION,
    LEGACY_EVENT_NOTIFICATION_ACTION,
    LEGACY_WS_PREFIX,
    MAX_HOME_TEXT_LEN,
    WS_PROTOCOL_VERSION,
)
from .ws_sync import (
    async_get_synced_settings,
    async_list_backups,
    async_load_ambient_settings,
    async_record_backup_metadata,
    async_save_ambient_settings,
    async_save_synced_settings,
)

_LOGGER = logging.getLogger(__name__)


def _find_coordinator(hass: HomeAssistant, device_id: str) -> Any | None:
    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    for coord in coordinators.values():
        if coord.config_entry.data.get(CONF_DEVICE_ID) == device_id:
            return coord
        if coord.data.device_id == device_id:
            return coord
    return None


def _verify_ws_device(
    hass: HomeAssistant, device_id: str, device_secret: str
) -> Any | None:
    coord = _find_coordinator(hass, device_id)
    if coord is None:
        return None
    expected = coord.config_entry.data.get(CONF_DEVICE_SECRET)
    if not verify_device_secret(expected, device_secret):
        return None
    return coord


@callback
def async_register_ws_commands(hass: HomeAssistant) -> None:
    """Register smarthome_launcher/* commands and flick_tv/* deprecation aliases."""
    if hass.data.get(DATA_WS_REGISTERED):
        return

    for prefix in (DOMAIN, LEGACY_WS_PREFIX):
        _register_for_prefix(hass, prefix)

    websocket_api.async_register_command(hass, ws_devices_snapshot)
    websocket_api.async_register_command(hass, ws_ambient_config)
    websocket_api.async_register_command(hass, ws_ambient_payload)
    websocket_api.async_register_command(hass, ws_briefing_context)
    websocket_api.async_register_command(hass, ws_device_action)
    hass.data[DATA_WS_REGISTERED] = True


def _register_for_prefix(hass: HomeAssistant, prefix: str) -> None:
    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{prefix}/connect",
            vol.Required("device_id"): vol.All(str, vol.Length(min=1, max=64)),
            vol.Optional("name"): vol.All(str, vol.Length(max=80)),
            vol.Optional("protocol", default=WS_PROTOCOL_VERSION): int,
            vol.Required("device_secret"): vol.All(str, vol.Length(min=16, max=128)),
            vol.Optional("pairing_code"): vol.All(str, vol.Length(min=4, max=12)),
        }
    )
    @callback
    def _ws_connect(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        device_id = msg["device_id"]
        coord = _verify_ws_device(hass, device_id, msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        sessions = hass.data.setdefault(DATA_ACTIVE_WS_SESSIONS, {})
        sessions[device_id] = (connection, msg["id"])
        coord.data.native_ha_connected = True
        coord.data.online = True
        coord.async_set_updated_data(coord.data)

        def _cleanup() -> None:
            if sessions.get(device_id) == (connection, msg["id"]):
                sessions.pop(device_id, None)
                coord.data.native_ha_connected = False
                coord.async_set_updated_data(coord.data)

        connection.subscriptions[msg["id"]] = _cleanup
        connection.send_result(
            msg["id"],
            {
                "ok": True,
                "protocol": WS_PROTOCOL_VERSION,
                "domain": DOMAIN,
                "legacy_alias": prefix == LEGACY_WS_PREFIX,
            },
        )

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{prefix}/status",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("version"): str,
            vol.Optional("device_class"): str,
            vol.Optional("current_app"): vol.Any(str, None),
            vol.Optional("profile"): vol.Any(dict, str, None),
            vol.Optional("profiles"): list,
            vol.Optional("themes"): list,
            vol.Optional("theme"): vol.Any(str, None),
            vol.Optional("capabilities"): list,
            vol.Optional("updates"): list,
        }
    )
    @callback
    def _ws_status(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        coord.apply_ws_status(msg)
        connection.send_result(msg["id"], {"ok": True})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{prefix}/result",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("request_id"): str,
            vol.Required("success"): bool,
            vol.Optional("data"): dict,
            vol.Optional("error"): vol.Any(str, None),
        }
    )
    @callback
    def _ws_result(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        connection.send_result(msg["id"], {"ok": True})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{prefix}/notification_action",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("notification_id"): str,
            vol.Required("action_id"): str,
        }
    )
    @callback
    def _ws_notification_action(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        pending = hass.data.get(DATA_PENDING_NOTIFICATIONS, {})
        valid_actions = pending.get(msg["notification_id"])
        if valid_actions is not None and msg["action_id"] not in valid_actions:
            connection.send_error(msg["id"], "invalid_action", "Unknown action id")
            return
        payload = {
            "device_id": msg["device_id"],
            "notification_id": msg["notification_id"],
            "action_id": msg["action_id"],
        }
        hass.bus.async_fire(EVENT_NOTIFICATION_ACTION, payload)
        if prefix == LEGACY_WS_PREFIX:
            hass.bus.async_fire(LEGACY_EVENT_NOTIFICATION_ACTION, payload)
        connection.send_result(msg["id"], {"ok": True})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{prefix}/home_text",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("profile_id"): str,
            vol.Required("profile_generation"): vol.All(int, vol.Range(min=1)),
        }
    )
    @callback
    def _ws_home_text(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        connection.send_result(msg["id"], {"ok": True})
        connection.send_message(
            websocket_api.event_message(
                msg["id"],
                {
                    "profile_id": msg["profile_id"],
                    "profile_generation": msg["profile_generation"],
                    "revision": 1,
                    "text": str(coord.data.home_banner_text)[:MAX_HOME_TEXT_LEN],
                    "show_for_children": False,
                },
            )
        )

    for handler in (
        _ws_connect,
        _ws_status,
        _ws_result,
        _ws_notification_action,
        _ws_home_text,
    ):
        websocket_api.async_register_command(hass, handler)

    if prefix == DOMAIN:
        _register_v2_sync_commands(hass)


def _register_v2_sync_commands(hass: HomeAssistant) -> None:
    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/updates_snapshot",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("updates"): list,
        }
    )
    @callback
    def _ws_updates_snapshot(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        coord.apply_updates_snapshot(msg["updates"])
        connection.send_result(msg["id"], {"ok": True, "count": len(coord.data.updates)})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/update_progress",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("id"): str,
            vol.Optional("item_id"): str,
            vol.Optional("in_progress", default=True): bool,
            vol.Optional("percent"): vol.Any(int, float, None),
            vol.Optional("installed_version"): vol.Any(str, None),
        }
    )
    @callback
    def _ws_update_progress(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        coord.apply_update_progress(msg)
        connection.send_result(msg["id"], {"ok": True})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/ambilight_palette",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("active", default=True): bool,
            vol.Optional("rgb"): list,
            vol.Optional("avg_rgb"): list,
            vol.Optional("segments"): list,
            vol.Optional("wallpaper_id"): str,
            vol.Optional("transition"): vol.Any(int, float),
        }
    )
    @websocket_api.async_response
    async def _ws_ambilight_palette(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        runtime = coord.config_entry.runtime_data
        result = await runtime.ambilight.async_handle_palette(msg)
        coord.data.vitals.ambilight_active = runtime.ambilight.active
        coord.async_set_updated_data(coord.data)
        connection.send_result(msg["id"], result)

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/sync_delta",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("entity_ids"): list,
        }
    )
    @callback
    def _ws_sync_delta(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        allowlist = list(
            msg.get("entity_ids")
            or coord.config_entry.options.get(CONF_SYNC_ENTITY_ALLOWLIST)
            or []
        )
        states: list[dict[str, Any]] = []
        for eid in allowlist[:200]:
            st = hass.states.get(str(eid))
            if st is not None:
                states.append(
                    {
                        "entity_id": st.entity_id,
                        "state": st.state,
                        "last_changed": st.last_changed.isoformat(),
                    }
                )
        connection.send_result(msg["id"], {"ok": True, "states": states})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/settings_sync",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("settings"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_settings_sync(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        if "settings" in msg:
            saved = await async_save_synced_settings(
                hass, msg["device_id"], msg["settings"]
            )
            connection.send_result(msg["id"], {"ok": True, "settings": saved})
        else:
            all_settings = await async_get_synced_settings(hass)
            connection.send_result(msg["id"], {"ok": True, "devices": all_settings})

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/backup_sync",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("metadata"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_backup_sync(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = _verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        if "metadata" in msg:
            meta = await async_record_backup_metadata(
                hass, msg["device_id"], msg["metadata"]
            )
            coord.data.last_backup_at = str(meta.get("created_at") or "")
            coord.async_set_updated_data(coord.data)
            connection.send_result(msg["id"], {"ok": True, "backup": meta})
        else:
            items = await async_list_backups(hass, msg["device_id"])
            connection.send_result(msg["id"], {"ok": True, "backups": items})

    for handler in (
        _ws_updates_snapshot,
        _ws_update_progress,
        _ws_ambilight_palette,
        _ws_sync_delta,
        _ws_settings_sync,
        _ws_backup_sync,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/devices_snapshot"})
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
                        "installed_version": u.installed_version,
                        "latest_version": u.latest_version,
                        "update_available": u.update_available,
                        "in_progress": u.in_progress,
                        "progress": u.progress,
                    }
                    for u in d.updates.values()
                ],
            }
        )
    connection.send_result(msg["id"], {"ok": True, "devices": devices})


@websocket_api.websocket_command(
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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ambient_payload"})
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
        msg["id"],
        {"ok": True, "settings": settings, "briefing": briefing},
    )


@websocket_api.websocket_command(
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
    coord = coords.get(msg.get("entry_id")) if msg.get("entry_id") else next(iter(coords.values()), None)
    opts = dict(coord.config_entry.options) if coord else {}
    connection.send_result(msg["id"], {"ok": True, "briefing": build_briefing_context(hass, opts)})


@websocket_api.websocket_command(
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
    elif action == "check_updates" and hub.companion is not None:
        await hub.companion.async_check_updates()
    elif action == "install_update" and hub.companion is not None:
        await hub.companion.async_install_update(str(data["id"]), data.get("version"))
    elif action == "send_text":
        await hub.async_send_text(str(data.get("text", "")))
    else:
        connection.send_error(msg["id"], "invalid_action", f"Unsupported action: {action}")
        return
    connection.send_result(msg["id"], {"ok": True})


@callback
def async_send_device_command(
    hass: HomeAssistant,
    device_id: str,
    command: str,
    data: dict[str, Any] | None = None,
    *,
    request_id: str = "ha-cmd",
) -> bool:
    """Push a command frame to a connected smarthome_launcher/* WS client."""
    session = hass.data.get(DATA_ACTIVE_WS_SESSIONS, {}).get(device_id)
    if session is None:
        return False
    connection, sub_id = session
    connection.send_message(
        websocket_api.event_message(
            sub_id,
            {
                "type": "command",
                "protocol": WS_PROTOCOL_VERSION,
                "request_id": request_id,
                "command": command,
                "data": data or {},
            },
        )
    )
    return True
