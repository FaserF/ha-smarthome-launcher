"""WebSocket command registration for the Unified Device Mesh relay."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
from .device_mesh_relay import (
    async_dispatch_handoff,
    async_pull_handoff,
    async_push_clipboard,
    async_report_activity,
    async_send_connect_command,
    async_together_action,
    list_mesh_fleet_state,
    register_mesh_ui_subscriber,
    resolve_mesh_pending,
)


def _ws(schema: dict[Any, Any]) -> Callable[[Any], Any]:
    return websocket_api.websocket_command(schema)


@callback
def register_mesh_device_commands(
    hass: HomeAssistant,
    verify_ws_device: Callable[[HomeAssistant, str, str], Any],
) -> None:
    """Register device-authenticated smarthome_launcher/mesh_* WS commands."""

    @_ws({vol.Required("type"): f"{DOMAIN}/mesh_fleet_state", vol.Required("device_id"): str, vol.Required("device_secret"): str})
    @callback
    def _ws_mesh_fleet_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        connection.send_result(msg["id"], list_mesh_fleet_state(hass))

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_activity_report",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("activity"): dict,
        }
    )
    @callback
    def _ws_mesh_activity_report(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        sent = async_report_activity(hass, msg["device_id"], msg["activity"])
        connection.send_result(msg["id"], {"ok": True, "broadcast_count": sent})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_connect_command",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
            vol.Required("command"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_mesh_connect_command(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        res = await async_send_connect_command(hass, msg["device_id"], msg["target_device_id"], msg["command"])
        connection.send_result(msg["id"], res)

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_handoff_dispatch",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
            vol.Required("envelope"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_mesh_handoff_dispatch(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        res = await async_dispatch_handoff(hass, msg["device_id"], msg["target_device_id"], msg["envelope"])
        connection.send_result(msg["id"], res)

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_handoff_ack",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("request_id"): str,
            vol.Required("payload"): dict,
        }
    )
    @callback
    def _ws_mesh_handoff_ack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        resolved = resolve_mesh_pending(hass, msg["request_id"], msg["payload"])
        connection.send_result(msg["id"], {"ok": True, "resolved": resolved})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_handoff_pull",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("source_device_id"): str,
        }
    )
    @websocket_api.async_response
    async def _ws_mesh_handoff_pull(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        env = await async_pull_handoff(hass, msg["device_id"], msg["source_device_id"])
        connection.send_result(msg["id"], {"ok": env is not None, "envelope": env})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_clipboard_push",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("item"): dict,
        }
    )
    @callback
    def _ws_mesh_clipboard_push(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        connection.send_result(msg["id"], async_push_clipboard(hass, msg["device_id"], msg["item"]))

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/mesh_together_action",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("action"): str,
            vol.Required("room"): dict,
        }
    )
    @callback
    def _ws_mesh_together_action(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(msg["id"], "unauthorized", "Invalid device credentials")
            return
        room = async_together_action(hass, msg["device_id"], msg["action"], msg["room"])
        connection.send_result(msg["id"], {"ok": True, "room": room})

    for handler in (
        _ws_mesh_fleet_state,
        _ws_mesh_activity_report,
        _ws_mesh_connect_command,
        _ws_mesh_handoff_dispatch,
        _ws_mesh_handoff_ack,
        _ws_mesh_handoff_pull,
        _ws_mesh_clipboard_push,
        _ws_mesh_together_action,
    ):
        websocket_api.async_register_command(hass, handler)


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_subscribe"})
@callback
def ws_ui_mesh_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Subscribe a UI / Web PWA connection to live Device Mesh updates."""
    cleanup = register_mesh_ui_subscriber(hass, connection, msg["id"])
    connection.subscriptions[msg["id"]] = cleanup
    connection.send_result(msg["id"], {"ok": True, **list_mesh_fleet_state(hass)})


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_fleet_state"})
@callback
def ws_ui_mesh_fleet_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_result(msg["id"], list_mesh_fleet_state(hass))


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_connect_command", vol.Required("target_device_id"): str, vol.Required("command"): dict})
@websocket_api.async_response
async def ws_ui_mesh_connect_command(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    res = await async_send_connect_command(hass, "web_ui", msg["target_device_id"], msg["command"])
    connection.send_result(msg["id"], res)


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_handoff_dispatch", vol.Required("target_device_id"): str, vol.Required("envelope"): dict})
@websocket_api.async_response
async def ws_ui_mesh_handoff_dispatch(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    res = await async_dispatch_handoff(hass, "web_ui", msg["target_device_id"], msg["envelope"])
    connection.send_result(msg["id"], res)


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_handoff_pull", vol.Required("source_device_id"): str})
@websocket_api.async_response
async def ws_ui_mesh_handoff_pull(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    env = await async_pull_handoff(hass, "web_ui", msg["source_device_id"])
    connection.send_result(msg["id"], {"ok": env is not None, "envelope": env})


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_clipboard_push", vol.Required("item"): dict})
@callback
def ws_ui_mesh_clipboard_push(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_result(msg["id"], async_push_clipboard(hass, "web_ui", msg["item"]))


@_ws({vol.Required("type"): f"{DOMAIN}/ui_mesh_together_action", vol.Required("action"): str, vol.Required("room"): dict})
@callback
def ws_ui_mesh_together_action(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    room = async_together_action(hass, "web_ui", msg["action"], msg["room"])
    connection.send_result(msg["id"], {"ok": True, "room": room})


UI_MESH_WS_HANDLERS = (
    ws_ui_mesh_subscribe,
    ws_ui_mesh_fleet_state,
    ws_ui_mesh_connect_command,
    ws_ui_mesh_handoff_dispatch,
    ws_ui_mesh_handoff_pull,
    ws_ui_mesh_clipboard_push,
    ws_ui_mesh_together_action,
)
