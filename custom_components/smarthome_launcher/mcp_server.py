"""Opt-in Streamable HTTP MCP endpoint for Smart Home Launcher (/api/smarthome_launcher/mcp)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import (
    CONF_MCP_API_TOKEN,
    CONF_MCP_ENABLED,
    CONF_MCP_READ_ONLY,
    DOMAIN,
)
from .mcp_tools import build_launcher_mcp_core

try:
    from faserf_ha_templates.mcp_server_base import (  # type: ignore[import-not-found]
        HaMcpConfig,
        async_register_ha_mcp_view,
    )
except ImportError:
    from .mcp_server_base import HaMcpConfig, async_register_ha_mcp_view

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def _resolve_mcp_config(hass: HomeAssistant) -> HaMcpConfig:
    for entry in hass.config_entries.async_entries(DOMAIN):
        merged = {**entry.data, **entry.options}
        if merged.get(CONF_MCP_ENABLED):
            return HaMcpConfig(
                enabled=True,
                api_token=str(merged.get(CONF_MCP_API_TOKEN) or "").strip(),
                read_only=bool(merged.get(CONF_MCP_READ_ONLY, False)),
            )
    return HaMcpConfig(enabled=False, api_token="", read_only=False)


def async_setup_mcp_server(hass: HomeAssistant) -> None:
    """Idempotently register the opt-in /api/smarthome_launcher/mcp HTTP view."""
    if not hasattr(hass, "http"):
        return
    core = build_launcher_mcp_core(hass)
    async_register_ha_mcp_view(hass, DOMAIN, core, lambda: _resolve_mcp_config(hass))
