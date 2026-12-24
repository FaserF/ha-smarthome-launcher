"""Tests for universal handoff client methods, services, proximity tracking, and WS APIs."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.const import (
    DATA_MEDIA_HUB_MAP,
    DOMAIN,
    SERVICE_HANDOFF,
    SERVICE_HANDOFF_PROXIMITY,
    SETUP_MODE_MEDIA_HUB,
)
from custom_components.smarthome_launcher.exceptions import CannotConnect, InvalidAuth
from custom_components.smarthome_launcher.handoff import (
    async_track_proximity_entities,
    build_handoff_payload,
)
from custom_components.smarthome_launcher.media_hub_client import MediaHubApiClient
from custom_components.smarthome_launcher.media_hub_coordinator import (
    MediaHubCoordinator,
)
from custom_components.smarthome_launcher.services import async_register_services
from custom_components.smarthome_launcher.ws_api import async_register_ws_commands


class _FakeResponse:
    """Minimal async context manager emulating aiohttp.ClientResponse."""

    def __init__(
        self,
        status: int = 200,
        json_data: Any = None,
        text_data: str = "",
    ) -> None:
        self.status = status
        self._json = json_data if json_data is not None else {}
        self._text = text_data

    async def __aenter__(self) -> _FakeResponse:
        return self

    async def __aexit__(self, *_args: Any) -> bool:
        return False

    async def json(self) -> Any:
        return self._json

    async def text(self) -> str:
        return self._text


def _make_session(response: _FakeResponse | Exception) -> MagicMock:
    session = MagicMock(spec=aiohttp.ClientSession)
    if isinstance(response, Exception):
        session.request = MagicMock(side_effect=response)
    else:
        session.request = MagicMock(return_value=response)
    return session


def _register_fake_hub(
    hass: HomeAssistant,
    *,
    entry_id_suffix: str = "1",
    client: MagicMock | None = None,
) -> tuple[MockConfigEntry, MagicMock]:
    api_client = client or MagicMock(spec=MediaHubApiClient)
    if client is None:
        api_client.get_handoff_targets = AsyncMock(
            return_value={"targets": [{"id": "tv-1"}], "groups": []}
        )
        api_client.send_handoff = AsyncMock(
            return_value={"status": "dispatched", "handoff_id": "hf-1"}
        )
        api_client.control_handoff = AsyncMock(return_value={"ok": True})
        api_client.pull_handoff = AsyncMock(return_value={"ok": True})
        api_client.report_proximity = AsyncMock(
            return_value={"action": "suggestion_sent", "room": "kitchen"}
        )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Media Hub {entry_id_suffix}",
        data={"setup_mode": SETUP_MODE_MEDIA_HUB},
        options={},
    )
    entry.add_to_hass(hass)
    coord = MediaHubCoordinator(hass, api_client, entry)
    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})[entry.entry_id] = coord
    return entry, api_client


@pytest.mark.parametrize(
    ("method_name", "expected_http", "expected_path", "arg"),
    [
        ("get_handoff_targets", "GET", "/api/v1/handoff/targets", None),
        (
            "send_handoff",
            "POST",
            "/api/v1/handoff",
            {"kind": "music_audio", "title": "Track A"},
        ),
        (
            "control_handoff",
            "POST",
            "/api/v1/handoff/control",
            {"handoff_id": "hf-1", "action": "pause"},
        ),
        (
            "pull_handoff",
            "POST",
            "/api/v1/handoff/pull",
            {"source_device_id": "phone-1", "target_device_id": "tv-1"},
        ),
        (
            "report_proximity",
            "POST",
            "/api/v1/handoff/proximity",
            {"room": "living_room", "user_id": "u1"},
        ),
    ],
)
async def test_client_handoff_methods(
    method_name: str,
    expected_http: str,
    expected_path: str,
    arg: dict[str, Any] | None,
) -> None:
    """Verify all 5 handoff REST methods on MediaHubApiClient."""
    session = _make_session(_FakeResponse(200, {"ok": True, "path": expected_path}))
    client = MediaHubApiClient("192.0.2.10", 8198, session, api_key="secret-tok")

    method = getattr(client, method_name)
    res = await (method() if arg is None else method(arg))
    assert res == {"ok": True, "path": expected_path}

    session.request.assert_called_once()
    call_args = session.request.call_args
    assert call_args.args == (expected_http, f"http://192.0.2.10:8198{expected_path}")
    assert call_args.kwargs["json"] == arg
    assert call_args.kwargs["headers"]["X-Auth-Token"] == "secret-tok"


async def test_client_handoff_errors() -> None:
    """Verify 401/403 -> InvalidAuth and 5xx/ClientError -> CannotConnect."""
    unauth = MediaHubApiClient(
        "192.0.2.10", 8198, _make_session(_FakeResponse(401, text_data="denied"))
    )
    with pytest.raises(InvalidAuth):
        await unauth.get_handoff_targets()

    server_err = MediaHubApiClient(
        "192.0.2.10", 8198, _make_session(_FakeResponse(503, text_data="down"))
    )
    with pytest.raises(CannotConnect, match="HTTP 503"):
        await server_err.send_handoff({"kind": "web_url", "web_url": "https://a.test"})

    net_err = MediaHubApiClient(
        "192.0.2.10", 8198, _make_session(aiohttp.ClientConnectionError("boom"))
    )
    with pytest.raises(CannotConnect, match="boom"):
        await net_err.report_proximity({"room": "office"})


async def test_handoff_service_full_payload_and_response(hass: HomeAssistant) -> None:
    """Verify smarthome_launcher.handoff forwards all universal fields."""
    _entry, client = _register_fake_hub(hass)
    async_register_services(hass)

    data = {
        "kind": "cinema_video",
        "title": "Movie Night",
        "target_ids": ["tv-living", "soundbar"],
        "forced_protocol": "google_cast",
        "item_id": "movie-42",
        "video_id": "vid-99",
        "stream_url": "https://media.example.test/stream.m3u8",
        "position_ms": 125000,
        "audio_stream_index": 1,
        "subtitle_stream_index": 2,
        "virtual_app_id": "cinema_hub",
        "virtual_app_route": "/player/42",
        "virtual_app_state_json": '{"muted":false}',
        "web_url": "https://media.example.test/watch",
        "clipboard_text": "hello",
        "together_room_id": "room-7",
        "pause_source_on_success": False,
    }
    resp = await hass.services.async_call(
        DOMAIN, SERVICE_HANDOFF, data, blocking=True, return_response=True
    )
    assert resp == {"status": "dispatched", "handoff_id": "hf-1"}
    client.send_handoff.assert_awaited_once_with(data)


async def test_handoff_service_minimal_multi_hub_and_errors(
    hass: HomeAssistant,
) -> None:
    """Verify defaults, entry_id targeting, multi-hub fanout, and missing hub errors."""
    async_register_services(hass)

    with pytest.raises(CannotConnect, match="No Media Hub"):
        await hass.services.async_call(
            DOMAIN, SERVICE_HANDOFF, {"kind": "music_audio"}, blocking=True
        )

    entry1, client1 = _register_fake_hub(hass, entry_id_suffix="1")
    _entry2, client2 = _register_fake_hub(hass, entry_id_suffix="2")
    client2.send_handoff = AsyncMock(return_value={"status": "queued", "id": "2"})

    # Specific entry_id routes to one client only
    await hass.services.async_call(
        DOMAIN,
        SERVICE_HANDOFF,
        {"entry_id": entry1.entry_id, "kind": "web_url", "web_url": "https://x.test"},
        blocking=True,
    )
    client1.send_handoff.assert_awaited_once_with(
        {
            "kind": "web_url",
            "web_url": "https://x.test",
            "pause_source_on_success": True,
        }
    )
    client2.send_handoff.assert_not_awaited()

    # Unknown entry_id raises CannotConnect
    with pytest.raises(CannotConnect, match="not found"):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_HANDOFF,
            {"entry_id": "missing", "kind": "music_audio"},
            blocking=True,
        )

    # Omitting entry_id dispatches to both hubs and wraps results
    resp = await hass.services.async_call(
        DOMAIN,
        SERVICE_HANDOFF,
        {"kind": "clipboard_text", "clipboard_text": "note"},
        blocking=True,
        return_response=True,
    )
    assert resp == {
        "results": [
            {"status": "dispatched", "handoff_id": "hf-1"},
            {"status": "queued", "id": "2"},
        ]
    }
    assert client2.send_handoff.await_count == 1


@pytest.mark.parametrize(
    "bad_data",
    [
        {},
        {"kind": "invalid_kind"},
        {"kind": "music_audio", "forced_protocol": "unknown_proto"},
        {"kind": "music_audio", "position_ms": -10},
        {"kind": "virtual_app", "virtual_app_state_json": {"not": "a string"}},
    ],
)
async def test_handoff_service_schema_validation(
    hass: HomeAssistant, bad_data: dict[str, Any]
) -> None:
    """Reject invalid handoff service payloads at schema level."""
    _register_fake_hub(hass)
    async_register_services(hass)
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, SERVICE_HANDOFF, bad_data, blocking=True)


async def test_handoff_proximity_service_and_validation(hass: HomeAssistant) -> None:
    """Verify smarthome_launcher.handoff_proximity service and schema checks."""
    async_register_services(hass)
    with pytest.raises(CannotConnect, match="No Media Hub"):
        await hass.services.async_call(
            DOMAIN, SERVICE_HANDOFF_PROXIMITY, {"room": "kitchen"}, blocking=True
        )

    _entry, client = _register_fake_hub(hass)
    payload = {
        "room": "kitchen",
        "previous_room": "living_room",
        "user_id": "alex",
        "person_entity_id": "person.alex",
        "source_entity_id": "sensor.ble_room",
        "confidence": 0.92,
        "source": "ble",
        "device_id": "phone-1",
        "auto_switch": True,
    }
    resp = await hass.services.async_call(
        DOMAIN,
        SERVICE_HANDOFF_PROXIMITY,
        payload,
        blocking=True,
        return_response=True,
    )
    assert resp == {"action": "suggestion_sent", "room": "kitchen"}
    client.report_proximity.assert_awaited_once_with(payload)

    for bad in ({"room": ""}, {"room": "office", "confidence": 1.5}):
        with pytest.raises(vol.Invalid):
            await hass.services.async_call(
                DOMAIN, SERVICE_HANDOFF_PROXIMITY, bad, blocking=True
            )


async def test_track_proximity_entities_transitions_and_errors(
    hass: HomeAssistant,
) -> None:
    """Forward valid room changes, ignore noise, handle errors, and unsubscribe."""
    _entry, client = _register_fake_hub(hass)
    unsub = async_track_proximity_entities(
        hass,
        ["sensor.room_tracker", "person.alex"],
        user_id="alex",
        source="ha_ble",
    )

    hass.states.async_set("sensor.room_tracker", "unknown")
    await hass.async_block_till_done()
    client.report_proximity.assert_not_awaited()

    hass.states.async_set("sensor.room_tracker", "living_room")
    await hass.async_block_till_done()
    client.report_proximity.assert_awaited_with(
        {
            "room": "living_room",
            "source": "ha_ble",
            "source_entity_id": "sensor.room_tracker",
            "user_id": "alex",
        }
    )

    # Same room state with attribute change does not re-fire
    client.report_proximity.reset_mock()
    hass.states.async_set("sensor.room_tracker", "living_room", {"rssi": -55})
    await hass.async_block_till_done()
    client.report_proximity.assert_not_awaited()

    # Transition forwards previous_room
    hass.states.async_set("sensor.room_tracker", "kitchen")
    await hass.async_block_till_done()
    client.report_proximity.assert_awaited_once_with(
        {
            "room": "kitchen",
            "previous_room": "living_room",
            "source": "ha_ble",
            "source_entity_id": "sensor.room_tracker",
            "user_id": "alex",
        }
    )

    # Person entity with state 'home' extracts room attribute
    client.report_proximity.reset_mock()
    hass.states.async_set("person.alex", "home", {"room": "office"})
    await hass.async_block_till_done()
    client.report_proximity.assert_awaited_once_with(
        {
            "room": "office",
            "source": "ha_ble",
            "source_entity_id": "person.alex",
            "user_id": "alex",
        }
    )

    # Errors are logged, not raised
    client.report_proximity.side_effect = CannotConnect("offline")
    hass.states.async_set("sensor.room_tracker", "bedroom")
    await hass.async_block_till_done()

    # Unsubscribe stops forwarding
    client.report_proximity.reset_mock()
    client.report_proximity.side_effect = None
    unsub()
    hass.states.async_set("sensor.room_tracker", "studio")
    await hass.async_block_till_done()
    client.report_proximity.assert_not_awaited()


async def test_ws_handoff_commands(hass: HomeAssistant, hass_ws_client) -> None:
    """Verify smarthome_launcher/handoff_targets and handoff_send WS commands."""
    async_register_ws_commands(hass)
    client_ws = await hass_ws_client(hass)

    # No hub configured -> not_found
    await client_ws.send_json({"id": 1, "type": f"{DOMAIN}/handoff_targets"})
    msg = await client_ws.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "not_found"

    entry, api_client = _register_fake_hub(hass)

    # handoff_targets success
    await client_ws.send_json(
        {"id": 2, "type": f"{DOMAIN}/handoff_targets", "entry_id": entry.entry_id}
    )
    msg = await client_ws.receive_json()
    assert msg["success"] is True
    assert msg["result"] == {"ok": True, "targets": [{"id": "tv-1"}], "groups": []}

    # handoff_targets auth error
    api_client.get_handoff_targets.side_effect = InvalidAuth("bad key")
    await client_ws.send_json({"id": 3, "type": f"{DOMAIN}/handoff_targets"})
    msg = await client_ws.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "unauthorized"

    # handoff_send invalid payload rejected by schema
    await client_ws.send_json(
        {
            "id": 4,
            "type": f"{DOMAIN}/handoff_send",
            "payload": {"kind": "not_real"},
        }
    )
    msg = await client_ws.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "invalid_format"

    # handoff_send success
    await client_ws.send_json(
        {
            "id": 5,
            "type": f"{DOMAIN}/handoff_send",
            "entry_id": entry.entry_id,
            "payload": {
                "kind": "video_youtube",
                "video_id": "abc123",
                "target_ids": ["tv-1"],
            },
        }
    )
    msg = await client_ws.receive_json()
    assert msg["success"] is True
    assert msg["result"] == {
        "ok": True,
        "status": "dispatched",
        "handoff_id": "hf-1",
    }
    api_client.send_handoff.assert_awaited_once_with(
        {
            "kind": "video_youtube",
            "video_id": "abc123",
            "target_ids": ["tv-1"],
            "pause_source_on_success": True,
        }
    )

    # handoff_send preserves explicit ok=False from backend
    api_client.send_handoff.return_value = {"ok": False, "error": "rejected"}
    await client_ws.send_json(
        {
            "id": 6,
            "type": f"{DOMAIN}/handoff_send",
            "payload": {"kind": "music_audio"},
        }
    )
    msg = await client_ws.receive_json()
    assert msg["success"] is True
    assert msg["result"] == {"ok": False, "error": "rejected"}

    # handoff_send connection error
    api_client.send_handoff.side_effect = CannotConnect("timeout")
    await client_ws.send_json(
        {
            "id": 7,
            "type": f"{DOMAIN}/handoff_send",
            "payload": {"kind": "music_audio"},
        }
    )
    msg = await client_ws.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "media_hub_error"

    assert build_handoff_payload({"kind": "web_url", "ignored": 1}) == {
        "kind": "web_url"
    }
