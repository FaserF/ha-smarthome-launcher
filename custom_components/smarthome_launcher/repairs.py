"""Repair issue helpers for Smart Home Launcher."""

from __future__ import annotations

from homeassistant.components.repairs import ConfirmRepairFlow, RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN


class _RestartRequiredRepairFlow(RepairsFlow):
    """Confirm restart after integration self-update."""

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        if user_input is not None:
            await self.hass.services.async_call("homeassistant", "restart")
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="init")


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict | None
) -> RepairsFlow:
    """Create a repair flow for fixable integration issues."""
    if issue_id.startswith("restart_required_"):
        return _RestartRequiredRepairFlow()
    return ConfirmRepairFlow()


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
