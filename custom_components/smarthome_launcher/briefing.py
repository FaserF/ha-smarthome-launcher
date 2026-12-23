"""Generic HA-native briefing and ambient insight builder (zero hardcoded entities)."""

from __future__ import annotations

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
                "detail": f"Level {warning['state']}",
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
                "title": "Pending Updates",
                "detail": f"{len(pending_updates)} available",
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
        "integrations_discovery": discover_installed_integrations(hass),
    }
