"""Universal handoff services and proximity room-tracker helpers."""

from __future__ import annotations

import logging
from typing import Any, cast

import voluptuous as vol
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    State,
    SupportsResponse,
    callback,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    DATA_MEDIA_HUB_MAP,
    DOMAIN,
    SERVICE_HANDOFF,
    SERVICE_HANDOFF_PROXIMITY,
)
from .exceptions import CannotConnect, InvalidAuth
from .media_hub_client import MediaHubApiClient

_LOGGER = logging.getLogger(__name__)

HANDOFF_CONTENT_KINDS: tuple[str, ...] = (
    "music_audio",
    "video_youtube",
    "cinema_video",
    "live_tv",
    "camera_stream",
    "virtual_app",
    "web_url",
    "clipboard_text",
    "shared_file",
    "screen_mirror",
    "voice_call",
    "continuity_camera",
)

HANDOFF_PROTOCOLS: tuple[str, ...] = (
    "faserf_peer",
    "server_relay",
    "google_cast",
    "matter_casting",
    "airplay_2",
    "dlna_upnp",
    "home_assistant",
)

HANDOFF_PAYLOAD_KEYS: tuple[str, ...] = (
    "kind",
    "title",
    "target_ids",
    "forced_protocol",
    "item_id",
    "video_id",
    "stream_url",
    "position_ms",
    "audio_stream_index",
    "subtitle_stream_index",
    "virtual_app_id",
    "virtual_app_route",
    "virtual_app_state_json",
    "web_url",
    "clipboard_text",
    "together_room_id",
    "pause_source_on_success",
)

HANDOFF_PAYLOAD_FIELDS: dict[Any, Any] = {
    vol.Required("kind"): vol.In(HANDOFF_CONTENT_KINDS),
    vol.Optional("title"): cv.string,
    vol.Optional("target_ids"): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("forced_protocol"): vol.In(HANDOFF_PROTOCOLS),
    vol.Optional("item_id"): cv.string,
    vol.Optional("video_id"): cv.string,
    vol.Optional("stream_url"): cv.string,
    vol.Optional("position_ms"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional("audio_stream_index"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional("subtitle_stream_index"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    vol.Optional("virtual_app_id"): cv.string,
    vol.Optional("virtual_app_route"): cv.string,
    vol.Optional("virtual_app_state_json"): cv.string,
    vol.Optional("web_url"): cv.string,
    vol.Optional("clipboard_text"): cv.string,
    vol.Optional("together_room_id"): cv.string,
    vol.Optional("pause_source_on_success", default=True): cv.boolean,
}

HANDOFF_PAYLOAD_SCHEMA = vol.Schema(HANDOFF_PAYLOAD_FIELDS)

HANDOFF_SERVICE_SCHEMA = vol.Schema(
    {vol.Optional("entry_id"): cv.string, **HANDOFF_PAYLOAD_FIELDS}
)

HANDOFF_PROXIMITY_SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("room"): vol.All(cv.string, vol.Length(min=1)),
        vol.Optional("user_id"): cv.string,
        vol.Optional("person_entity_id"): cv.entity_id,
        vol.Optional("source_entity_id"): cv.entity_id,
        vol.Optional("previous_room"): cv.string,
        vol.Optional("confidence"): vol.All(
            vol.Coerce(float), vol.Range(min=0.0, max=1.0)
        ),
        vol.Optional("source"): cv.string,
        vol.Optional("device_id"): cv.string,
        vol.Optional("auto_switch"): cv.boolean,
    }
)

_IGNORED_ROOM_STATES = frozenset({"", "unknown", "unavailable", "not_home", "away"})


def resolve_media_hub_clients(
    hass: HomeAssistant, entry_id: str | None = None
) -> list[MediaHubApiClient]:
    """Return configured Media Hub API clients, optionally filtered by entry_id."""
    hubs = hass.data.get(DATA_MEDIA_HUB_MAP, {})
    if entry_id:
        coord = hubs.get(entry_id)
        client = getattr(coord, "client", None) if coord is not None else None
        if client is None:
            raise CannotConnect(f"Media Hub entry '{entry_id}' not found")
        return [client]
    clients = [
        c.client for c in hubs.values() if getattr(c, "client", None) is not None
    ]
    if not clients:
        raise CannotConnect("No Media Hub instance configured")
    return clients


def build_handoff_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Filter service/WS input down to clean universal handoff payload fields."""
    payload: dict[str, Any] = {}
    for key in HANDOFF_PAYLOAD_KEYS:
        value = data.get(key)
        if value is not None:
            payload[key] = list(value) if key == "target_ids" else value
    return payload


def build_proximity_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Build proximity report payload excluding HA-local routing keys."""
    return {k: v for k, v in data.items() if k != "entry_id" and v is not None}


def _extract_room(state: State | None) -> str | None:
    if state is None:
        return None
    raw = str(state.state).strip()
    if raw.lower() in _IGNORED_ROOM_STATES:
        return None
    if raw.lower() == "home":
        attr_room = state.attributes.get("room") or state.attributes.get("area")
        if isinstance(attr_room, str) and attr_room.strip():
            return attr_room.strip()
        return None
    return raw


def async_track_proximity_entities(
    hass: HomeAssistant,
    entity_ids: list[str],
    *,
    entry_id: str | None = None,
    user_id: str | None = None,
    source: str = "ha_tracker",
) -> CALLBACK_TYPE:
    """Forward HA room/person/BLE tracker transitions to Media Hub proximity API."""

    async def _forward(payload: dict[str, Any]) -> None:
        try:
            clients = resolve_media_hub_clients(hass, entry_id)
        except CannotConnect as exc:
            _LOGGER.debug("Skipping proximity forward: %s", exc)
            return
        for client in clients:
            try:
                await client.report_proximity(payload)
            except (CannotConnect, InvalidAuth) as exc:
                _LOGGER.warning(
                    "Failed to forward proximity transition for room '%s': %s",
                    payload.get("room"),
                    exc,
                )

    @callback
    def _on_state_change(event: Event[EventStateChangedData]) -> None:
        new_room = _extract_room(event.data.get("new_state"))
        if new_room is None:
            return
        old_room = _extract_room(event.data.get("old_state"))
        if new_room == old_room:
            return
        payload: dict[str, Any] = {
            "room": new_room,
            "source": source,
            "source_entity_id": event.data["entity_id"],
        }
        if old_room is not None:
            payload["previous_room"] = old_room
        if user_id:
            payload["user_id"] = user_id
        hass.async_create_task(_forward(payload))

    return async_track_state_change_event(hass, entity_ids, _on_state_change)


def async_register_handoff_services(hass: HomeAssistant) -> None:
    """Register universal handoff and proximity services on Home Assistant."""

    async def _handle_handoff(call: ServiceCall) -> ServiceResponse:
        from .device_mesh_relay import async_dispatch_handoff
        from .remote_settings_relay import list_fleet_devices

        payload = build_handoff_payload(dict(call.data))
        target_ids = [str(t) for t in payload.get("target_ids") or []]
        fleet_ids = {d["deviceId"] for d in list_fleet_devices(hass)}
        try:
            clients = resolve_media_hub_clients(hass, call.data.get("entry_id"))
        except CannotConnect:
            clients = []

        if not clients or (target_ids and all(tid in fleet_ids for tid in target_ids)):
            mesh_results = [
                await async_dispatch_handoff(hass, "home_assistant", tid, payload)
                for tid in (target_ids or sorted(fleet_ids))
            ]
            return (
                mesh_results[0]
                if len(mesh_results) == 1
                else cast(ServiceResponse, {"results": mesh_results})
            )
        results: list[dict[str, Any]] = []
        for client in clients:
            results.append(await client.send_handoff(payload))
        return (
            results[0]
            if len(results) == 1
            else cast(ServiceResponse, {"results": results})
        )

    async def _handle_handoff_proximity(call: ServiceCall) -> ServiceResponse:
        clients = resolve_media_hub_clients(hass, call.data.get("entry_id"))
        payload = build_proximity_payload(dict(call.data))
        results: list[dict[str, Any]] = []
        for client in clients:
            results.append(await client.report_proximity(payload))
        return (
            results[0]
            if len(results) == 1
            else cast(ServiceResponse, {"results": results})
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_HANDOFF,
        _handle_handoff,
        schema=HANDOFF_SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_HANDOFF_PROXIMITY,
        _handle_handoff_proximity,
        schema=HANDOFF_PROXIMITY_SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
