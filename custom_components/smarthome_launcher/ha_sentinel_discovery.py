"""Thin re-export shim delegating to centralized faserf-ha-templates."""

from __future__ import annotations

from typing import Any

try:
    from faserf_ha_templates import ha_sentinel_discovery as _hsd
except ImportError:
    _hsd = None  # type: ignore[assignment]

CONF_SENTINEL_ANALYTICS_OPT_IN: str = getattr(
    _hsd, "CONF_SENTINEL_ANALYTICS_OPT_IN", "sentinel_analytics_opt_in"
)
CONF_SENTINEL_ISSUES_OPT_IN: str = getattr(
    _hsd, "CONF_SENTINEL_ISSUES_OPT_IN", "sentinel_issues_opt_in"
)
SENTINEL_DOMAIN: str = getattr(_hsd, "SENTINEL_DOMAIN", "ha_sentinel")
SENTINEL_REPO_URL: str = getattr(
    _hsd, "SENTINEL_REPO_URL", "https://github.com/FaserF/ha-sentinel"
)


def default_anonymous_counters() -> dict[str, Any]:
    fn = getattr(_hsd, "default_anonymous_counters", None)
    return fn() if callable(fn) else {}


def is_ha_sentinel_installed(hass: Any) -> bool:
    fn = getattr(_hsd, "is_ha_sentinel_installed", None)
    return bool(fn(hass)) if callable(fn) else False


async def async_register_with_ha_sentinel(*args: Any, **kwargs: Any) -> Any:
    fn = getattr(_hsd, "async_register_with_ha_sentinel", None)
    return await fn(*args, **kwargs) if callable(fn) else None


__all__ = [
    "CONF_SENTINEL_ANALYTICS_OPT_IN",
    "CONF_SENTINEL_ISSUES_OPT_IN",
    "SENTINEL_DOMAIN",
    "SENTINEL_REPO_URL",
    "async_register_with_ha_sentinel",
    "default_anonymous_counters",
    "is_ha_sentinel_installed",
]
