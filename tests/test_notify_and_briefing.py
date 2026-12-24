"""Unit tests for canonical topics, Du-Form HTML briefing, and tag-aware notify payloads."""

from __future__ import annotations

from custom_components.smarthome_launcher.briefing import (
    CANONICAL_TOPICS,
    build_du_form_briefing_html,
)
from custom_components.smarthome_launcher.notify import build_notify_payload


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
