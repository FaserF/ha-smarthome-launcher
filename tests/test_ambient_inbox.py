"""Tests for HA ambient inbox, living-room privacy redaction, and spotlight stage."""

from __future__ import annotations

from custom_components.smarthome_launcher.ambient_inbox import (
    MAX_STATUS_PILLS,
    build_spotlight_stage,
    dismiss_ambient_notice,
    get_active_notices,
    record_ambient_notice,
    snooze_ambient_topic,
)


class _DummyHass:
    def __init__(self) -> None:
        self.data: dict = {}


def test_ambient_inbox_record_redact_dismiss_and_snooze() -> None:
    hass = _DummyHass()
    record_ambient_notice(
        hass,
        {
            "id": "chat-1",
            "topic": "comms",
            "title": "Alice",
            "message": "Secret code 9876",
            "occurrence_count": 2,
        },
    )
    record_ambient_notice(
        hass,
        {
            "id": "door-1",
            "topic": "smarthome",
            "triage_tier": "urgent",
            "title": "Front door",
            "message": "Ring",
            "camera_entity_id": "camera.front",
        },
    )
    redacted = get_active_notices(hass, living_room_privacy=True)  # type: ignore[arg-type]
    assert len(redacted) == 2
    assert redacted[0]["id"] == "door-1"
    assert redacted[0]["snapshot_url"] == "/api/camera_proxy/camera.front"
    chat = next(n for n in redacted if n["id"] == "chat-1")
    assert "9876" not in chat["message"]
    assert "2 new messages" in chat["message"]

    assert dismiss_ambient_notice(hass, "door-1", broadcast=False) is True  # type: ignore[arg-type]
    snooze_ambient_topic(hass, "comms", 3600, broadcast=False)  # type: ignore[arg-type]
    assert get_active_notices(hass, living_room_privacy=True) == []  # type: ignore[arg-type]


def test_spotlight_stage_adaptive_one_to_two_and_pill_cap() -> None:
    calm = build_spotlight_stage(
        notices=[],
        appliances=[],
        insights=[
            {"category": "AI BRIEFING", "title": "Good morning", "subtitle": "Sunny"}
        ],
        kpis=["⚡ 200 W", "💡 2", "🚆 On time", "Overflow"],
        settings={"show_fleet_pill": True},
        local_hour=9,
        fleet_pill="🤖 1 agent",
    )
    assert calm["has_pinned_alert"] is False
    assert calm["primary_card"] is not None
    assert calm["secondary_card"] is None
    assert len(calm["status_pills"]) == MAX_STATUS_PILLS

    live = build_spotlight_stage(
        notices=[
            {
                "id": "d",
                "triage_tier": "urgent",
                "title": "Doorbell",
                "message": "Motion",
                "camera_entity_id": "camera.front",
            }
        ],
        appliances=[
            {
                "id": "timer.pasta",
                "name": "Pasta",
                "state_label": "Running",
                "eta_label": "4m",
                "progress_percent": 60,
            }
        ],
        insights=[{"category": "NEWS", "title": "Headline", "subtitle": "Source"}],
        kpis=[],
        settings={},
        local_hour=18,
    )
    assert live["has_pinned_alert"] is True
    assert live["primary_card"]["kind"] == "camera_alert"
    assert live["primary_card"]["dwell_multiplier"] == 2.0
    assert live["secondary_card"] is not None
