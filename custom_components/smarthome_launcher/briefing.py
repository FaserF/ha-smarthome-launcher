"""Generic HA-native briefing and Du-Form HTML insight builder (zero hardcoded entities)."""

from __future__ import annotations

import html
from typing import Any

from homeassistant.core import HomeAssistant

from .const import (
    CONF_BRIEFING_CALENDARS,
    CONF_BRIEFING_ENERGY_ENTITY,
    CONF_BRIEFING_MEDIA_ENTITIES,
    CONF_BRIEFING_PRECIP_ENTITY,
    CONF_BRIEFING_TRANSIT_ENTITIES,
    CONF_BRIEFING_WARNING_ENTITY,
    CONF_BRIEFING_WEATHER_ENTITY,
    DATA_COORDINATOR_MAP,
)
from .integrations_discovery import discover_installed_integrations

CANONICAL_TOPICS: tuple[str, ...] = (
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

TOPIC_BADGES: dict[str, str] = {
    "infra": "🛡️ Infra",
    "code": "💻 Code",
    "smarthome": "🏠 Smart Home",
    "comms": "📬 Comms & Office",
    "qa": "🔍 QA",
    "finance": "💶 Finance",
    "devices": "🎮 Devices",
    "commute": "🚆 Mobility & Wetter",
    "janitor": "🧹 Janitor",
    "assistant": "✨ Assistenz",
}


def _state_summary(hass: HomeAssistant, entity_id: str | None) -> dict[str, Any] | None:
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None:
        return None
    return {
        "entity_id": entity_id,
        "state": state.state,
        "name": state.attributes.get("friendly_name", entity_id),
        "attributes": {
            k: v
            for k, v in state.attributes.items()
            if isinstance(v, (str, int, float, bool)) or v is None
        },
    }


def _normalize_du_form(text: str) -> str:
    """Ensure German user-facing strings stay in informal Du-Form."""
    replacements = (
        ("Können Sie", "Kannst du"),
        ("Möchten Sie", "Möchtest du"),
        ("Haben Sie", "Hast du"),
        ("Wollen Sie", "Willst du"),
        ("Bitte prüfen Sie", "Bitte prüfe"),
        ("für Sie", "für dich"),
        ("Ihnen", "dir"),
        ("Ihre ", "deine "),
        ("Ihrer ", "deiner "),
        ("Ihrem ", "deinem "),
        ("Ihren ", "deinen "),
        ("Ihr ", "dein "),
    )
    out = text
    for formal, informal in replacements:
        out = out.replace(formal, informal)
    return out


def build_briefing_context(
    hass: HomeAssistant,
    options: dict[str, Any],
) -> dict[str, Any]:
    """Assemble a generic smart-home briefing strictly from configured entities."""
    weather = _state_summary(hass, options.get(CONF_BRIEFING_WEATHER_ENTITY))
    precipitation = _state_summary(hass, options.get(CONF_BRIEFING_PRECIP_ENTITY))
    warning = _state_summary(hass, options.get(CONF_BRIEFING_WARNING_ENTITY))
    energy = _state_summary(hass, options.get(CONF_BRIEFING_ENERGY_ENTITY))

    transit = [
        item
        for eid in (options.get(CONF_BRIEFING_TRANSIT_ENTITIES) or [])
        if (item := _state_summary(hass, eid)) is not None
    ]
    calendars = [
        item
        for eid in (options.get(CONF_BRIEFING_CALENDARS) or [])
        if (item := _state_summary(hass, eid)) is not None
    ]
    media = [
        item
        for eid in (options.get(CONF_BRIEFING_MEDIA_ENTITIES) or [])
        if (item := _state_summary(hass, eid)) is not None
    ]

    pending_updates: list[dict[str, Any]] = []
    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    for coord in coordinators.values():
        state = getattr(coord, "data", None)
        if state is None:
            continue
        for item in getattr(state, "updates", {}).values():
            if item.update_available:
                pending_updates.append(
                    {
                        "device": state.device_name,
                        "id": item.item_id,
                        "name": item.name,
                        "installed_version": item.installed_version,
                        "latest_version": item.latest_version,
                    }
                )

    insights: list[dict[str, str]] = []
    if weather is not None:
        temp = weather["attributes"].get("temperature")
        unit = weather["attributes"].get("temperature_unit", "°C")
        detail = f"{temp}{unit}" if temp is not None else weather["state"]
        insights.append(
            {"id": "weather", "title": weather["name"], "detail": str(detail)}
        )
    if warning is not None and warning["state"] not in ("0", "none", "unknown", "off"):
        insights.append(
            {
                "id": "warning",
                "title": warning["name"],
                "detail": f"Stufe {warning['state']}",
            }
        )
    if energy is not None:
        unit = energy["attributes"].get("unit_of_measurement", "W")
        insights.append(
            {
                "id": "energy",
                "title": energy["name"],
                "detail": f"{energy['state']} {unit}".strip(),
            }
        )
    if pending_updates:
        insights.append(
            {
                "id": "updates",
                "title": "Offene Updates",
                "detail": f"{len(pending_updates)} verfügbar",
            }
        )

    return {
        "weather": weather,
        "precipitation": precipitation,
        "warning": warning,
        "energy": energy,
        "transit": transit,
        "calendars": calendars,
        "media": media,
        "pending_updates": pending_updates,
        "insights": insights,
        "topics": list(CANONICAL_TOPICS),
        "integrations_discovery": discover_installed_integrations(hass),
    }


def build_du_form_briefing_html(
    context: dict[str, Any],
    *,
    topic: str = "smarthome",
    heading: str = "Dein Smart-Home-Briefing",
) -> str:
    """Render a compact Telegram/Launcher-ready Du-Form HTML card with expandable details."""
    safe_topic = topic if topic in CANONICAL_TOPICS else "assistant"
    badge = TOPIC_BADGES.get(safe_topic, "✨ Assistenz")
    insights = context.get("insights") or []
    summary_parts = [
        f"• <b>{html.escape(str(item.get('title') or ''))}</b>: "
        f"{html.escape(str(item.get('detail') or ''))}"
        for item in insights[:5]
    ]
    lead = (
        "\n".join(summary_parts)
        if summary_parts
        else "Alles ruhig – aktuell keine Auffälligkeiten für dich."
    )

    detail_lines: list[str] = []
    for key, label in (
        ("transit", "ÖPNV"),
        ("calendars", "Termine"),
        ("media", "Medien"),
    ):
        entries = context.get(key) or []
        if entries:
            names = ", ".join(
                html.escape(str(e.get("name") or e.get("entity_id") or ""))
                for e in entries[:4]
            )
            detail_lines.append(f"{label}: {names}")
    updates = context.get("pending_updates") or []
    if updates:
        detail_lines.append(f"Updates bereit: {len(updates)}")

    header = f"<b>{html.escape(badge)} · {html.escape(_normalize_du_form(heading))}</b>"
    body = _normalize_du_form(lead)
    if not detail_lines:
        return f"{header}\n{body}"
    details_html = _normalize_du_form("\n".join(detail_lines))
    return (
        f"{header}\n{body}\n"
        f"<blockquote expandable>{details_html}</blockquote>"
    )
