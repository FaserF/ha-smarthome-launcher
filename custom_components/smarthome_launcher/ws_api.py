"""Unified Home Assistant WebSocket API (smarthome_launcher/* + flick_tv/* alias)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .auth_manager import verify_device_secret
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
from .remote_settings_relay import (
    async_broadcast_settings_push,
    async_fetch_remote_settings_schema,
    async_mutate_remote_setting,
    list_fleet_devices,
    resolve_pending_response,
)
from .ws_api_handlers import UI_WS_HANDLERS, _ws
from .ws_sync import (
    async_get_synced_settings,
    async_list_backups,
    async_record_backup_metadata,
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

    for handler in UI_WS_HANDLERS:
        websocket_api.async_register_command(hass, handler)
    hass.data[DATA_WS_REGISTERED] = True


def _register_for_prefix(hass: HomeAssistant, prefix: str) -> None:
    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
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

    @_ws(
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
            vol.Optional("media"): vol.Any(dict, None),
            vol.Optional("now_playing"): vol.Any(dict, None),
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        coord.apply_ws_status(msg)
        connection.send_result(msg["id"], {"ok": True})

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        connection.send_result(msg["id"], {"ok": True})

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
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

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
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
    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        coord.apply_updates_snapshot(msg["updates"])
        connection.send_result(
            msg["id"], {"ok": True, "count": len(coord.data.updates)}
        )

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/update_progress",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("id"): str,
            vol.Optional("item_id"): str,
            vol.Optional("in_progress", default=True): bool,
            vol.Optional("percent"): vol.Any(int, float, None),
            vol.Optional("progress"): vol.Any(int, float, None),
            vol.Optional("installed_version"): vol.Any(str, None),
            vol.Optional("latest_version"): vol.Any(str, None),
            vol.Optional("update_available"): vol.Any(bool, None),
            vol.Optional("phase"): vol.Any(str, None),
            vol.Optional("status_message"): vol.Any(str, None),
            vol.Optional("install_method"): vol.Any(str, None),
            vol.Optional("last_error"): vol.Any(str, None),
            vol.Optional("last_checked"): vol.Any(str, int, float, None),
            vol.Optional("name"): vol.Any(str, None),
            vol.Optional("title"): vol.Any(str, None),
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        coord.apply_update_progress(msg)
        connection.send_result(msg["id"], {"ok": True})

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        runtime = coord.config_entry.runtime_data
        result = await runtime.ambilight.async_handle_palette(msg)
        coord.data.vitals.ambilight_active = runtime.ambilight.active
        coord.async_set_updated_data(coord.data)
        connection.send_result(msg["id"], result)

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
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

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        if "settings" in msg:
            saved = await async_save_synced_settings(
                hass, msg["device_id"], msg["settings"]
            )
            connection.send_result(msg["id"], {"ok": True, "settings": saved})
        else:
            all_settings = await async_get_synced_settings(hass)
            connection.send_result(msg["id"], {"ok": True, "devices": all_settings})

    @_ws(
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
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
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

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/fleet_devices",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
        }
    )
    @callback
    def _ws_fleet_devices(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        connection.send_result(msg["id"], {"ok": True, "devices": list_fleet_devices(hass)})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/remote_settings_get",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
        }
    )
    @websocket_api.async_response
    async def _ws_remote_settings_get(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        try:
            schema = await async_fetch_remote_settings_schema(hass, msg["target_device_id"])
            connection.send_result(msg["id"], {"ok": True, "schema": schema})
        except RuntimeError as err:
            connection.send_error(msg["id"], "device_unreachable", str(err))

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/remote_settings_mutate",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
            vol.Required("mutation"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_remote_settings_mutate(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        res = await async_mutate_remote_setting(
            hass, msg["target_device_id"], msg["mutation"]
        )
        connection.send_result(msg["id"], res)

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/settings_schema_response",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("request_id"): str,
            vol.Required("payload"): dict,
        }
    )
    @callback
    def _ws_settings_schema_response(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        resolved = resolve_pending_response(hass, msg["request_id"], msg["payload"])
        connection.send_result(msg["id"], {"ok": True, "resolved": resolved})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/settings_schema_push",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("revision"): int,
            vol.Optional("schema"): dict,
            vol.Optional("changed_entries"): list,
        }
    )
    @callback
    def _ws_settings_schema_push(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if _verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        sent = async_broadcast_settings_push(hass, msg["device_id"], msg)
        connection.send_result(msg["id"], {"ok": True, "broadcast_count": sent})

    for handler in (
        _ws_updates_snapshot,
        _ws_update_progress,
        _ws_ambilight_palette,
        _ws_sync_delta,
        _ws_settings_sync,
        _ws_backup_sync,
        _ws_fleet_devices,
        _ws_remote_settings_get,
        _ws_remote_settings_mutate,
        _ws_settings_schema_response,
        _ws_settings_schema_push,
    ):
        websocket_api.async_register_command(hass, handler)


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
