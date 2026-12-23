"""Auto-discovery of installed Home Assistant integrations for SmartHome Launcher."""

from __future__ import annotations

from typing import Any

# Generic integration catalog: domain -> (panel_path, entity_prefix, mode)
INTEGRATION_CATALOG: dict[str, tuple[str | None, str, str]] = {
    "finance_hub": ("finance-hub", "finance_hub", "ha_bridge"),
    "openwrt": ("openwrt", "openwrt", "ha_bridge"),
    "shielddns": ("shielddns", "shielddns", "hybrid"),
    "aegisbot": ("aegisbot", "aegisbot", "hybrid"),
    "db_infoscreen": (None, "db_infoscreen", "hybrid"),
    "jellyfin": (None, "jellyfin", "hybrid"),
    "headscale": (None, "headscale", "hybrid"),
    "tailscale": (None, "tailscale", "hybrid"),
    "paperless_ngx": (None, "paperless", "hybrid"),
}


def discover_installed_integrations(hass: Any) -> dict[str, dict[str, Any]]:
    """Return sanitized availability metadata for known HA integrations.

    Inspects only loaded component names and optional entity IDs — never exposes
    personal hostnames, internal IPs, tokens, or credentials.
    """
    config = getattr(hass, "config", None)
    components = {
        str(c).split(".", 1)[0].strip().lower()
        for c in (getattr(config, "components", None) or ())
    }

    entity_prefixes: set[str] = set()
    states = getattr(hass, "states", None)
    async_entity_ids = getattr(states, "async_entity_ids", None)
    if callable(async_entity_ids):
        for eid in async_entity_ids() or ():
            eid_str = str(eid).lower()
            for domain, (_, prefix, _) in INTEGRATION_CATALOG.items():
                if prefix in eid_str:
                    entity_prefixes.add(domain)

    discovered: dict[str, dict[str, Any]] = {}
    for domain, (panel_path, prefix, mode) in INTEGRATION_CATALOG.items():
        if domain in components or domain in entity_prefixes:
            discovered[domain] = {
                "available": True,
                "panel_path": panel_path,
                "entity_prefix": prefix,
                "mode": mode,
            }
    return discovered
