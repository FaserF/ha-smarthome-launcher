"""Diagnostics with strict HA 2026.12+ secret and issue redaction."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import ISSUE_KEYS_TO_REDACT

TO_REDACT = set(ISSUE_KEYS_TO_REDACT)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a Smart Home Launcher config entry."""
    runtime = entry.runtime_data
    state = runtime.coordinator.data
    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "state": {
            "online": state.online,
            "device_class": state.device_class,
            "launcher_version": state.launcher_version,
            "active_transport": state.active_transport,
            "native_ha_connected": state.native_ha_connected,
            "capabilities": state.capabilities,
            "updates_count": len(state.updates),
            "pending_updates": sum(
                1 for item in state.updates.values() if item.update_available
            ),
        },
    }
