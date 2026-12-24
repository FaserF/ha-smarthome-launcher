"""Unit tests for canonical topics, Du-Form HTML briefing, and tag-aware notify payloads."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.briefing import (
    CANONICAL_TOPICS,
    build_du_form_briefing_html,
)
from custom_components.smarthome_launcher.const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_SECRET,
    CONF_HOST,
    DATA_COORDINATOR_MAP,
    DATA_PENDING_NOTIFICATIONS,
    DOMAIN,
    EVENT_NOTIFICATION_ACTION,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.models import LauncherRuntimeData
from custom_components.smarthome_launcher.notify import (
    SmartHomeLauncherNotifyEntity,
    build_notify_payload,
)
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.ws_api import async_register_ws_commands


def test_canonical_topics_exact_ten() -> None:
    assert CANONICAL_TOPICS == (
        "infra",
        "code",
        "smarthome",
        "comms",
        "qa",
        "finance",
        "devices",
        "commute",
        "janitor",
        "assistant",
    )


def test_briefing_html_uses_du_form_and_expandable_block() -> None:
    html_out = build_du_form_briefing_html(
        {
            "insights": [{"id": "weather", "title": "Wetter", "detail": "18°C"}],
            "transit": [{"name": "S6 Zorneding"}],
            "pending_updates": [{"id": "1"}],
        },
        topic="commute",
        heading="Ihr Morgen-Briefing für Sie",
    )
    assert "<b>🚆 Mobility &amp; Wetter" in html_out
    assert (
        "dein Morgen-Briefing für dich" in html_out
        or "Morgen-Briefing für dich" in html_out
    )
    assert "für Sie" not in html_out
    assert "<blockquote expandable>" in html_out
    assert "S6 Zorneding" in html_out


def test_notify_payload_supports_replace_tag_and_default_feedback() -> None:
    payload = build_notify_payload(
        "Bitte prüfen Sie Ihren Status.",
        title="Hinweis für Sie",
        topic="infra",
        replace_tag="ci:repo/main",
        triage_tier="normal",
        expandable_details="Details für Ihnen",
    )
    assert payload["id"] == "ci:repo/main"
    assert payload["tag"] == "ci:repo/main"
    assert payload["replace_tag"] == "ci:repo/main"
    assert payload["topic"] == "infra"
    assert payload["parse_mode"] == "HTML"
    assert "Bitte prüfe deinen Status." in payload["message"]
    assert "für dich" in payload["title"]
    assert len(payload["actions"]) == 3
    assert payload["actions"][0]["id"] == "fb:up"


def test_notify_payload_urgent_and_unknown_topic_fallback() -> None:
    payload = build_notify_payload(
        "Container gestoppt",
        title="Notfall",
        topic="unknown_slug",
        triage_tier="urgent",
    )
    assert payload["topic"] == "assistant"
    assert payload["triage_tier"] == "urgent"
    assert payload["feedback"] is False
    assert "actions" not in payload


async def test_notify_entity_registers_action_ids_and_ws_accepts_them(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """Regression: notify entity must register action IDs so WS accepts button callbacks."""
    secret = "n" * 64
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Notify TV",
        data={
            CONF_HOST: "192.0.2.77",
            CONF_DEVICE_ID: "notify-tv-1",
            CONF_DEVICE_SECRET: secret,
        },
        options={},
    )
    entry.add_to_hass(hass)
    hub = TransportHub()
    coord = SmartHomeLauncherCoordinator(hass, entry, hub)
    entry.runtime_data = LauncherRuntimeData(coordinator=coord, hub=hub)
    hass.data.setdefault(DATA_COORDINATOR_MAP, {})[entry.entry_id] = coord
    async_register_ws_commands(hass)

    entity = SmartHomeLauncherNotifyEntity(coord)
    entity.hass = hass

    await entity.async_send_message(
        "Wäsche fertig",
        title="Waschmaschine",
        data={"tag": "washer_done", "actions": [{"id": "ack", "label": "OK"}]},
    )
    assert hass.data[DATA_PENDING_NOTIFICATIONS]["washer_done"] == {"ack"}

    await entity.async_send_message(
        "System Update bereit",
        title="Update",
        data={"tag": "upd_notice", "triage_tier": "normal"},
    )
    assert hass.data[DATA_PENDING_NOTIFICATIONS]["upd_notice"] == {
        "fb:up",
        "fb:snooze_2h",
        "fb:less",
    }

    client = await hass_ws_client(hass)
    events: list[dict[str, str]] = []
    hass.bus.async_listen(EVENT_NOTIFICATION_ACTION, lambda ev: events.append(ev.data))

    await client.send_json(
        {
            "id": 1,
            "type": f"{DOMAIN}/notification_action",
            "device_id": "notify-tv-1",
            "device_secret": secret,
            "notification_id": "washer_done",
            "action_id": "ack",
        }
    )
    ok_msg = await client.receive_json()
    await hass.async_block_till_done()
    assert ok_msg["success"] is True
    assert events and events[0]["action_id"] == "ack"

    await client.send_json(
        {
            "id": 2,
            "type": f"{DOMAIN}/notification_action",
            "device_id": "notify-tv-1",
            "device_secret": secret,
            "notification_id": "washer_done",
            "action_id": "bogus",
        }
    )
    err_msg = await client.receive_json()
    assert err_msg["success"] is False
    assert err_msg["error"]["code"] == "invalid_action"
