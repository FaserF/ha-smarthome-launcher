"""Unified Device Mesh relay over Home Assistant WebSocket and Companion v2."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DATA_ACTIVE_WS_SESSIONS, DOMAIN, WS_PROTOCOL_VERSION
from .remote_settings_relay import (
    _companion_url_for_coord,
    _find_coord,
    list_fleet_devices,
)

_LOGGER = logging.getLogger(__name__)

DATA_MESH_ACTIVITIES = f"{DOMAIN}_mesh_activities"
DATA_MESH_CLIPBOARD = f"{DOMAIN}_mesh_clipboard"
DATA_MESH_TOGETHER_ROOMS = f"{DOMAIN}_mesh_together_rooms"
DATA_MESH_PENDING = f"{DOMAIN}_mesh_pending"
DATA_MESH_UI_SUBS = f"{DOMAIN}_mesh_ui_subs"

MAX_CLIPBOARD_ITEMS = 20
RPC_TIMEOUT_SECONDS = 8.0

_HA_MEDIA_SERVICE_MAP: dict[str, str] = {
    "play": "media_play",
    "pause": "media_pause",
    "toggle": "media_play_pause",
    "stop": "media_stop",
    "next": "media_next_track",
    "previous": "media_previous_track",
}


def _activities(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    return hass.data.setdefault(DATA_MESH_ACTIVITIES, {})


def _clipboard(hass: HomeAssistant) -> list[dict[str, Any]]:
    return hass.data.setdefault(DATA_MESH_CLIPBOARD, [])


def _together_rooms(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    return hass.data.setdefault(DATA_MESH_TOGETHER_ROOMS, {})


def _pending(hass: HomeAssistant) -> dict[str, asyncio.Future[dict[str, Any]]]:
    return hass.data.setdefault(DATA_MESH_PENDING, {})


def _ui_subs(hass: HomeAssistant) -> dict[int, tuple[websocket_api.ActiveConnection, int]]:
    return hass.data.setdefault(DATA_MESH_UI_SUBS, {})


def register_mesh_ui_subscriber(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    sub_id: int,
) -> Any:
    """Register a UI / Web PWA connection for live Device Mesh events."""
    subs = _ui_subs(hass)
    key = id(connection) ^ (sub_id << 8)
    subs[key] = (connection, sub_id)

    @callback
    def _cleanup() -> None:
        subs.pop(key, None)

    return _cleanup


def resolve_mesh_pending(
    hass: HomeAssistant,
    request_id: str,
    payload: dict[str, Any],
) -> bool:
    """Resolve a pending WS mesh RPC future."""
    fut = _pending(hass).pop(request_id, None)
    if fut is None or fut.done():
        return False
    fut.set_result(payload)
    return True


def _broadcast_event(
    hass: HomeAssistant,
    event_type: str,
    payload: dict[str, Any],
    *,
    exclude_device_id: str | None = None,
) -> int:
    sent = 0
    sessions = hass.data.get(DATA_ACTIVE_WS_SESSIONS, {})
    frame = {"type": event_type, "protocol": WS_PROTOCOL_VERSION, **payload}
    for dev_id, session in list(sessions.items()):
        if exclude_device_id and dev_id == exclude_device_id:
            continue
        conn, sub_id = session
        try:
            conn.send_message(websocket_api.event_message(sub_id, frame))
            sent += 1
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Mesh event push to %s failed: %s", dev_id, err)
    for conn, sub_id in list(_ui_subs(hass).values()):
        try:
            conn.send_message(websocket_api.event_message(sub_id, frame))
            sent += 1
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Mesh UI event push failed: %s", err)
    return sent


def list_mesh_fleet_state(hass: HomeAssistant) -> dict[str, Any]:
    """Return enriched fleet devices, recent clipboard items, and active Together rooms."""
    acts = _activities(hass)
    devices: list[dict[str, Any]] = []
    for dev in list_fleet_devices(hass):
        enriched = dict(dev)
        act = acts.get(dev["deviceId"])
        if act is not None:
            enriched["activeActivity"] = act
        devices.append(enriched)
    return {
        "devices": devices,
        "clipboard": list(_clipboard(hass)),
        "togetherRooms": list(_together_rooms(hass).values()),
    }


def async_report_activity(
    hass: HomeAssistant,
    device_id: str,
    activity: dict[str, Any],
) -> int:
    """Store live device activity/playback and broadcast to all other fleet devices."""
    stamped = {
        **activity,
        "updatedAtEpochMs": int(activity.get("updatedAtEpochMs") or time.time() * 1000),
    }
    _activities(hass)[device_id] = stamped
    return _broadcast_event(
        hass,
        "mesh_activity_updated",
        {"deviceId": device_id, "activity": stamped},
        exclude_device_id=device_id,
    )


async def _send_ws_rpc(
    hass: HomeAssistant,
    target_device_id: str,
    command: str,
    data: dict[str, Any],
    *,
    request_id: str | None = None,
    timeout: float = RPC_TIMEOUT_SECONDS,
) -> dict[str, Any] | None:
    session = hass.data.get(DATA_ACTIVE_WS_SESSIONS, {}).get(target_device_id)
    if session is None:
        return None
    req_id = request_id or uuid.uuid4().hex
    loop = asyncio.get_running_loop()
    fut: asyncio.Future[dict[str, Any]] = loop.create_future()
    _pending(hass)[req_id] = fut
    conn, sub_id = session
    conn.send_message(
        websocket_api.event_message(
            sub_id,
            {
                "type": command,
                "protocol": WS_PROTOCOL_VERSION,
                "request_id": req_id,
                "data": data,
            },
        )
    )
    try:
        return await asyncio.wait_for(fut, timeout=timeout)
    except TimeoutError:
        _pending(hass).pop(req_id, None)
        return None


async def _call_ha_media_player(
    hass: HomeAssistant,
    entity_id: str,
    command: dict[str, Any],
) -> dict[str, Any]:
    action = str(command.get("action") or "").strip().lower()
    req_id = str(command.get("requestId") or uuid.uuid4().hex)
    data: dict[str, Any] = {"entity_id": entity_id}
    if action in _HA_MEDIA_SERVICE_MAP:
        service = _HA_MEDIA_SERVICE_MAP[action]
    elif action == "seek":
        service = "media_seek"
        data["seek_position"] = max(0.0, float(command.get("numberValue") or 0.0) / 1000.0)
    elif action == "volume":
        service = "volume_set"
        data["volume_level"] = max(0.0, min(1.0, float(command.get("numberValue") or 0.0)))
    elif action == "mute":
        service = "volume_mute"
        data["is_volume_muted"] = bool(command.get("boolValue", True))
    elif action == "shuffle":
        service = "shuffle_set"
        data["shuffle"] = bool(command.get("boolValue", False))
    elif action == "repeat":
        service = "repeat_set"
        data["repeat"] = str(command.get("stringValue") or "off")
    else:
        return {
            "handoffId": req_id,
            "targetDeviceId": entity_id,
            "ok": False,
            "message": f"Unsupported media_player action: {action}",
        }
    await hass.services.async_call("media_player", service, data, blocking=True)
    return {
        "handoffId": req_id,
        "targetDeviceId": entity_id,
        "ok": True,
        "message": f"Executed {service}",
        "transport": "home_assistant",
    }


async def _companion_fallback(
    hass: HomeAssistant,
    target_device_id: str,
    method: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    coord = _find_coord(hass, target_device_id)
    companion = getattr(coord, "companion_transport", None) if coord is not None else None
    if companion is None or _companion_url_for_coord(coord) is None:
        return None
    fn = getattr(companion, method, None)
    if fn is None:
        return None
    try:
        return await fn(payload)
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Companion mesh fallback %s failed for %s: %s", method, target_device_id, err)
        return None


async def async_send_connect_command(
    hass: HomeAssistant,
    source_device_id: str,
    target_device_id: str,
    command: dict[str, Any],
) -> dict[str, Any]:
    """Dispatch a Spotify-Connect command via HA media_player, WS RPC, or Companion v2."""
    if target_device_id.startswith("media_player."):
        return await _call_ha_media_player(hass, target_device_id, command)
    req_id = str(command.get("requestId") or uuid.uuid4().hex)
    enriched = {**command, "requestId": req_id, "sourceDeviceId": source_device_id, "targetDeviceId": target_device_id}
    res = await _send_ws_rpc(hass, target_device_id, "mesh_connect_command", enriched, request_id=req_id)
    if res is not None:
        return res
    fb = await _companion_fallback(hass, target_device_id, "async_mesh_connect_command", enriched)
    if fb is not None:
        return fb
    return {
        "handoffId": req_id,
        "targetDeviceId": target_device_id,
        "ok": False,
        "message": f"Target device {target_device_id} unreachable",
    }


async def async_dispatch_handoff(
    hass: HomeAssistant,
    source_device_id: str,
    target_device_id: str,
    envelope: dict[str, Any],
) -> dict[str, Any]:
    """Dispatch an auto-executing handoff envelope and await receiver ACK."""
    handoff_id = str(envelope.get("handoffId") or uuid.uuid4().hex)
    enriched = {
        **envelope,
        "handoffId": handoff_id,
        "sourceDeviceId": source_device_id,
        "targetDeviceId": target_device_id,
        "autoExecute": True,
    }
    res = await _send_ws_rpc(hass, target_device_id, "mesh_handoff_dispatch", enriched, request_id=handoff_id)
    if res is not None:
        return res
    fb = await _companion_fallback(hass, target_device_id, "async_mesh_handoff", enriched)
    if fb is not None:
        return fb
    return {
        "handoffId": handoff_id,
        "targetDeviceId": target_device_id,
        "ok": False,
        "message": f"Target device {target_device_id} unreachable",
    }


async def async_pull_handoff(
    hass: HomeAssistant,
    requester_device_id: str,
    source_device_id: str,
) -> dict[str, Any] | None:
    """Pull active media/app handoff envelope from source_device_id (WS RPC or cached activity)."""
    req_id = uuid.uuid4().hex
    res = await _send_ws_rpc(
        hass,
        source_device_id,
        "mesh_handoff_pull",
        {"requestId": req_id, "requesterDeviceId": requester_device_id},
        request_id=req_id,
        timeout=5.0,
    )
    if isinstance(res, dict) and res.get("envelope"):
        return dict(res["envelope"])
    act = _activities(hass).get(source_device_id)
    if act is None:
        return None
    pb = act.get("playback") or {}
    return {
        "handoffId": req_id,
        "sourceDeviceId": source_device_id,
        "targetDeviceId": requester_device_id,
        "kind": act.get("kind") or "virtual_app",
        "title": act.get("title") or pb.get("title") or act.get("appId") or "Activity",
        "subtitle": act.get("subtitle") or pb.get("artist"),
        "artworkUrl": act.get("artworkUrl") or pb.get("artworkUrl"),
        "streamUrl": pb.get("streamUrl"),
        "itemId": act.get("itemId") or pb.get("trackId"),
        "videoId": act.get("videoId"),
        "positionMs": int(pb.get("positionMs") or 0),
        "durationMs": int(pb.get("durationMs") or 0),
        "isPlaying": bool(pb.get("isPlaying", True)),
        "queue": list(pb.get("queue") or []),
        "queueIndex": int(pb.get("queueIndex") or 0),
        "shuffle": bool(pb.get("shuffle", False)),
        "repeatMode": str(pb.get("repeatMode") or "off"),
        "virtualAppId": act.get("appId"),
        "virtualAppRoute": act.get("route"),
        "virtualAppStateJson": act.get("stateJson"),
        "webUrl": act.get("webUrl"),
        "autoExecute": True,
        "pauseSourceOnAck": True,
    }


def async_push_clipboard(
    hass: HomeAssistant,
    source_device_id: str,
    item: dict[str, Any],
) -> dict[str, Any]:
    """Deduplicate, store (max 20), and broadcast clipboard entry to sibling devices."""
    text = str(item.get("text") or "").strip()
    if not text:
        return {"ok": False, "broadcast_count": 0}
    entry = {
        "id": str(item.get("id") or uuid.uuid4().hex),
        "text": text,
        "mimeType": str(item.get("mimeType") or "text/plain"),
        "sourceDeviceId": source_device_id,
        "sourceDeviceName": str(item.get("sourceDeviceName") or source_device_id),
        "updatedAtEpochMs": int(item.get("updatedAtEpochMs") or time.time() * 1000),
    }
    buf = _clipboard(hass)
    buf[:] = [entry, *[x for x in buf if x.get("text") != text]][:MAX_CLIPBOARD_ITEMS]
    sent = _broadcast_event(hass, "mesh_clipboard_updated", {"item": entry}, exclude_device_id=source_device_id)
    return {"ok": True, "item": entry, "broadcast_count": sent}


def async_together_action(
    hass: HomeAssistant,
    device_id: str,
    action: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    """Manage authoritative Together Mode rooms and broadcast server-timestamped state."""
    rooms = _together_rooms(hass)
    act = action.strip().lower()
    room_id = str(payload.get("roomId") or "").strip()
    if not room_id:
        room_id = uuid.uuid4().hex[:6].upper()
    now_ms = int(time.time() * 1000)

    if act == "leave":
        room = rooms.get(room_id)
        if room is not None:
            parts = [p for p in room.get("participants", []) if p != device_id]
            if not parts:
                rooms.pop(room_id, None)
                room = None
            else:
                room = {**room, "participants": parts, "serverTimestampMs": now_ms}
                rooms[room_id] = room
        _broadcast_event(hass, "mesh_together_updated", {"roomId": room_id, "room": room})
        return room

    existing = rooms.get(room_id) or {
        "roomId": room_id,
        "hostDeviceId": str(payload.get("hostDeviceId") or device_id),
        "kind": str(payload.get("kind") or "music_audio"),
        "itemId": str(payload.get("itemId") or ""),
        "title": str(payload.get("title") or ""),
        "positionMs": 0,
        "isPlaying": True,
        "participants": [],
    }
    parts = list(existing.get("participants") or [])
    if device_id not in parts:
        parts.append(device_id)
    room = {
        **existing,
        "kind": str(payload.get("kind") or existing["kind"]),
        "itemId": str(payload.get("itemId") or existing["itemId"]),
        "title": str(payload.get("title") or existing["title"]),
        "positionMs": max(0, int(payload.get("positionMs") if payload.get("positionMs") is not None else existing["positionMs"])),
        "isPlaying": bool(payload["isPlaying"]) if "isPlaying" in payload else bool(existing["isPlaying"]),
        "participants": parts,
        "serverTimestampMs": now_ms,
    }
    rooms[room_id] = room
    _broadcast_event(hass, "mesh_together_updated", {"roomId": room_id, "room": room})
    return room
