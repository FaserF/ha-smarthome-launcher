"""Unit tests for v2 HA Companion notify parity."""

from __future__ import annotations

from custom_components.smarthome_launcher.notify import build_notify_payload


def test_build_notify_payload_companion_parity() -> None:
    payload = build_notify_payload(
        "Paket kommt in 5 Min",
        "DHL Live",
        tag="dhl_123",
        extra={
            "image": "https://example.invalid/cam.jpg",
            "group": "deliveries",
            "channel": "live_updates",
            "importance": "high",
            "sticky": True,
            "progress": 80,
            "progress_max": 100,
            "color": "#38BDF8",
            "timeout": 45,
            "live_update": {"short_text": "5m", "eta": "14:20"},
            "actions": [
                {"action": "REPLY", "title": "Reply", "reply": True},
                {"action": "OPEN", "title": "Open", "uri": "app://track"},
            ],
        },
    )
    assert payload["source"] == "ha"
    assert payload["triage_tier"] == "urgent"
    assert payload["media_url"] == "https://example.invalid/cam.jpg"
    assert payload["thread_id"] == "deliveries"
    assert payload["accent_hex"] == "#38BDF8"
    assert payload["duration_s"] == 45
    assert payload["android"]["promoted_live_update"] is True
    assert payload["android"]["short_critical_text"] == "5m"
    assert payload["live_card"]["progress"] == 80
    assert payload["actions"][0]["is_inline_reply"] is True
    assert payload["actions"][1]["url"] == "app://track"


def test_build_notify_payload_clear_notification() -> None:
    payload = build_notify_payload("clear_notification", tag="dhl_123")
    assert payload["clear_notification"] is True
    assert payload["dismiss_id"] == "dhl_123"
    assert payload["message"] == ""
