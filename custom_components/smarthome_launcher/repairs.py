"""Repair issue helpers for Smart Home Launcher."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN


def async_create_auth_repair(
    hass: HomeAssistant, entry_id: str, device_name: str
) -> None:
    """Create a fixable repair issue when device authentication is revoked."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"auth_revoked_{entry_id}",
        is_fixable=False,
        is_persistent=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key="auth_revoked",
        translation_placeholders={"device_name": device_name},
    )


def async_delete_auth_repair(hass: HomeAssistant, entry_id: str) -> None:
    """Clear auth repair issue after successful re-authentication."""
    ir.async_delete_issue(hass, DOMAIN, f"auth_revoked_{entry_id}")
