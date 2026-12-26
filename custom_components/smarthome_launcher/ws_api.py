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
from .ws_api_handlers import UI_WS_HANDLERS, _ws
from .ws_api_mesh import register_mesh_device_commands
from .ws_api_sync import register_v2_sync_commands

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
        register_v2_sync_commands(hass, _verify_ws_device)
        register_mesh_device_commands(hass, _verify_ws_device)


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
