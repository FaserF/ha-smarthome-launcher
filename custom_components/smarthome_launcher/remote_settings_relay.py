"""Live cross-device remote settings relay over HA WebSocket and Companion v2."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import (
    CONF_HOST,
    CONF_PORT,
    DATA_ACTIVE_WS_SESSIONS,
    DATA_COORDINATOR_MAP,
    DOMAIN,
    WS_PROTOCOL_VERSION,
)

_LOGGER = logging.getLogger(__name__)

DATA_RS_PENDING = f"{DOMAIN}_remote_settings_pending"
DATA_RS_CACHE = f"{DOMAIN}_remote_settings_cache"
DATA_RS_UI_SUBS = f"{DOMAIN}_remote_settings_ui_subs"

PUSH_EVENT_NAME = "settings_schema_updated"


def _map_platform(device_class: str | None) -> str:
    norm = str(device_class or "").strip().lower()
    if norm in ("android_tv", "tv", "google_tv", "leanback"):
        return "android_tv"
    if norm in ("windows_desktop", "windows", "desktop", "pc", "win"):
        return "windows_desktop"
    if norm in ("web_pwa", "web", "pwa", "browser"):
        return "web_pwa"
    return "android_phone"


def _find_coord(hass: HomeAssistant, device_id: str) -> Any | None:
    for coord in hass.data.get(DATA_COORDINATOR_MAP, {}).values():
        if coord.data.device_id == device_id:
            return coord
        if coord.config_entry.data.get("device_id") == device_id:
            return coord
    return None


def _companion_url_for_coord(coord: Any) -> str | None:
    entry_data = getattr(getattr(coord, "config_entry", None), "data", {}) or {}
    host = str(entry_data.get(CONF_HOST) or "").strip()
    if not host:
        return None
    port = int(entry_data.get(CONF_PORT) or 8765)
    scheme = "https" if entry_data.get("use_tls") else "http"
    return f"{scheme}://{host}:{port}"


def list_fleet_devices(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Return all registered Smart Home Launcher devices with live online status."""
    ws_sessions = hass.data.get(DATA_ACTIVE_WS_SESSIONS, {})
    devices: list[dict[str, Any]] = []
    for coord in hass.data.get(DATA_COORDINATOR_MAP, {}).values():
        d = coord.data
        has_ws = d.device_id in ws_sessions
        item: dict[str, Any] = {
            "deviceId": d.device_id,
            "name": d.device_name or d.device_id,
            "platform": _map_platform(d.device_class),
            "online": bool(d.online or has_ws),
            "isLocal": False,
            "transport": "ha_ws" if has_ws else (d.active_transport or ""),
            "launcherVersion": str(d.launcher_version or ""),
        }
        companion_url = _companion_url_for_coord(coord)
        if companion_url:
            item["companionUrl"] = companion_url
        devices.append(item)
    return devices


def _pending_map(hass: HomeAssistant) -> dict[str, asyncio.Future[dict[str, Any]]]:
    return hass.data.setdefault(DATA_RS_PENDING, {})


def _schema_cache(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    return hass.data.setdefault(DATA_RS_CACHE, {})


def _ui_subs(hass: HomeAssistant) -> dict[int, tuple[websocket_api.ActiveConnection, int]]:
    return hass.data.setdefault(DATA_RS_UI_SUBS, {})


def register_ui_subscriber(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    sub_id: int,
) -> Any:
    """Register a UI/Web PWA WebSocket connection for live remote settings pushes."""
    subs = _ui_subs(hass)
    key = id(connection) ^ (sub_id << 8)
    subs[key] = (connection, sub_id)

    @callback
    def _cleanup() -> None:
        subs.pop(key, None)

    return _cleanup


def resolve_pending_response(
    hass: HomeAssistant,
    request_id: str,
    payload: dict[str, Any],
) -> bool:
    """Complete a pending WS RPC future matching request_id."""
    fut = _pending_map(hass).pop(request_id, None)
    if fut is None or fut.done():
        return False
    fut.set_result(payload)
    return True


def _send_ws_command(
    hass: HomeAssistant,
    device_id: str,
    command: str,
    data: dict[str, Any],
    request_id: str,
) -> bool:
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
                "data": data,
            },
        )
    )
    return True


async def _rpc_over_ws(
    hass: HomeAssistant,
    target_device_id: str,
    command: str,
    data: dict[str, Any],
    timeout: float,
) -> dict[str, Any] | None:
    req_id = str(data.get("requestId") or data.get("request_id") or uuid.uuid4())
    loop = asyncio.get_running_loop()
    fut: asyncio.Future[dict[str, Any]] = loop.create_future()
    pending = _pending_map(hass)
    pending[req_id] = fut
    if not _send_ws_command(hass, target_device_id, command, data, req_id):
        pending.pop(req_id, None)
        return None
    try:
        return await asyncio.wait_for(fut, timeout=timeout)
    except TimeoutError:
        pending.pop(req_id, None)
        _LOGGER.debug("Timed out waiting for %s from %s", command, target_device_id)
        return None


def _extract_companion(coord: Any) -> Any | None:
    if coord is None:
        return None
    hub = getattr(getattr(coord, "config_entry", None), "runtime_data", None)
    return getattr(hub, "companion", None) if hub is not None else None


async def async_fetch_remote_settings_schema(
    hass: HomeAssistant,
    target_device_id: str,
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Fetch live settings schema via active HA WS session, with Companion HTTP fallback."""
    coord = _find_coord(hass, target_device_id)
    ws_res = await _rpc_over_ws(
        hass,
        target_device_id,
        "settings_schema_get",
        {"targetDeviceId": target_device_id},
        timeout=timeout,
    )
    if isinstance(ws_res, dict):
        schema = ws_res.get("schema") if isinstance(ws_res.get("schema"), dict) else ws_res
        if isinstance(schema, dict) and schema.get("sections") is not None:
            schema = {**schema, "transport": schema.get("transport") or "ha_ws"}
            _schema_cache(hass)[target_device_id] = schema
            return schema
    companion = _extract_companion(coord)
    if companion is not None and hasattr(companion, "async_get_settings_schema"):
        try:
            comp_res = await companion.async_get_settings_schema()
            schema = comp_res.get("schema") if isinstance(comp_res.get("schema"), dict) else comp_res
            if isinstance(schema, dict) and schema.get("sections") is not None:
                schema = {**schema, "transport": "companion_direct"}
                _schema_cache(hass)[target_device_id] = schema
                return schema
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Companion settings schema fallback failed for %s: %s", target_device_id, err)
    if coord is None:
        raise RuntimeError(f"Device '{target_device_id}' not found")
    raise RuntimeError(f"Device '{target_device_id}' is offline or unreachable")


async def async_mutate_remote_setting(
    hass: HomeAssistant,
    target_device_id: str,
    mutation: dict[str, Any],
    *,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Relay a live settings mutation to target_device_id and broadcast updates on success."""
    coord = _find_coord(hass, target_device_id)
    req_id = str(mutation.get("requestId") or mutation.get("request_id") or uuid.uuid4())
    payload = {**mutation, "requestId": req_id, "targetDeviceId": target_device_id}
    result = await _rpc_over_ws(
        hass,
        target_device_id,
        "settings_mutate",
        payload,
        timeout=timeout,
    )
    if result is None:
        companion = _extract_companion(coord)
        if companion is not None and hasattr(companion, "async_mutate_setting"):
            try:
                result = await companion.async_mutate_setting(payload)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Companion mutate fallback failed for %s: %s", target_device_id, err)
    if result is None:
        return {
            "ok": False,
            "requestId": req_id,
            "targetDeviceId": target_device_id,
            "entryId": str(mutation.get("entryId") or ""),
            "revision": int(_schema_cache(hass).get(target_device_id, {}).get("revision") or 0),
            "error": f"Device '{target_device_id}' is offline or did not respond",
        }
    if result.get("ok"):
        updated_schema = result.get("updatedSchema")
        if isinstance(updated_schema, dict):
            _schema_cache(hass)[target_device_id] = updated_schema
        push_payload: dict[str, Any] = {
            "event": PUSH_EVENT_NAME,
            "deviceId": target_device_id,
            "revision": int(result.get("revision") or 0),
            "updatedAtEpochMs": int(time.time() * 1000),
        }
        if isinstance(updated_schema, dict):
            push_payload["schema"] = updated_schema
        if isinstance(result.get("updatedEntry"), dict):
            push_payload["changedEntries"] = [result["updatedEntry"]]
        async_broadcast_settings_push(hass, target_device_id, push_payload)
    return result


@callback
def async_broadcast_settings_push(
    hass: HomeAssistant,
    source_device_id: str,
    payload: dict[str, Any],
) -> int:
    """Broadcast settings_schema_updated to sibling device WS sessions and UI subscribers."""
    event = {
        "event": PUSH_EVENT_NAME,
        "deviceId": source_device_id,
        "revision": int(payload.get("revision") or 0),
        "updatedAtEpochMs": int(payload.get("updatedAtEpochMs") or time.time() * 1000),
    }
    if isinstance(payload.get("schema"), dict):
        event["schema"] = payload["schema"]
        _schema_cache(hass)[source_device_id] = payload["schema"]
    if isinstance(payload.get("changedEntries"), list):
        event["changedEntries"] = payload["changedEntries"]
    elif isinstance(payload.get("changed_entries"), list):
        event["changedEntries"] = payload["changed_entries"]

    sent = 0
    sessions = hass.data.get(DATA_ACTIVE_WS_SESSIONS, {})
    for dev_id, (connection, sub_id) in list(sessions.items()):
        if dev_id == source_device_id:
            continue
        try:
            connection.send_message(websocket_api.event_message(sub_id, event))
            sent += 1
        except Exception:  # noqa: BLE001
            sessions.pop(dev_id, None)

    subs = _ui_subs(hass)
    for key, (connection, sub_id) in list(subs.items()):
        try:
            connection.send_message(websocket_api.event_message(sub_id, event))
            sent += 1
        except Exception:  # noqa: BLE001
            subs.pop(key, None)
    return sent
