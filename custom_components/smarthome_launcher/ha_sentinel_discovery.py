"""Thin re-export shim delegating to centralized faserf-ha-templates."""

from __future__ import annotations

from faserf_ha_templates.ha_sentinel_discovery import (
    CONF_SENTINEL_ANALYTICS_OPT_IN,
    CONF_SENTINEL_ISSUES_OPT_IN,
    SENTINEL_DOMAIN,
    SENTINEL_REPO_URL,
    async_register_with_ha_sentinel,
    default_anonymous_counters,
    is_ha_sentinel_installed,
)

__all__ = [
    "CONF_SENTINEL_ANALYTICS_OPT_IN",
    "CONF_SENTINEL_ISSUES_OPT_IN",
    "SENTINEL_DOMAIN",
    "SENTINEL_REPO_URL",
    "async_register_with_ha_sentinel",
    "default_anonymous_counters",
    "is_ha_sentinel_installed",
]
