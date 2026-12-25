"""Auto-discovery of installed HA integrations, custom panels, and Ingress apps."""

from __future__ import annotations

import types
from typing import Any

# Generic integration catalog: domain -> (panel_path, entity_prefix, mode, title, category)
INTEGRATION_CATALOG: dict[str, tuple[str | None, str, str, str, str]] = {
    "finance_hub": (
        "finance-hub",
        "finance_hub",
        "ha_bridge",
        "Finance Hub",
        "productivity",
    ),
    "antigravity": (
        "antigravity",
        "antigravity",
        "ha_ingress",
        "Antigravity",
        "ai_agent",
    ),
    "drillisch": (None, "drillisch", "ha_native", "Drillisch", "network"),
    "openwrt": ("openwrt", "openwrt", "ha_bridge", "OpenWrt", "network"),
    "shielddns": ("shielddns", "shielddns", "hybrid", "ShieldDNS", "network"),
    "aegisbot": ("aegisbot", "aegisbot", "hybrid", "AegisBot", "security"),
    "paperless_ngx": (None, "paperless", "hybrid", "Paperless", "productivity"),
    "wikijs": (None, "wikijs", "hybrid", "Wiki.js", "productivity"),
    "komodo": (None, "komodo", "hybrid", "Komodo", "security"),
    "omniroute": (None, "omniroute", "hybrid", "OmniRoute", "ai_agent"),
    "db_infoscreen": (None, "db_infoscreen", "hybrid", "DB Infoscreen", "productivity"),
    "jellyfin": (None, "jellyfin", "hybrid", "Jellyfin", "media"),
    "headscale": (None, "headscale", "hybrid", "Headscale", "network"),
    "tailscale": (None, "tailscale", "hybrid", "Tailscale", "network"),
}

_CONTROLLABLE_DOMAINS = frozenset({"switch", "button", "script", "input_boolean"})
_SKIP_STATES = frozenset({"unknown", "unavailable", ""})
_IGNORED_PANEL_PATHS = frozenset(
    {
        "lovelace",
        "map",
        "logbook",
        "history",
        "config",
        "profile",
        "developer-tools",
        "media-browser",
        "energy",
        "calendar",
        "todo",
        "notfound",
    }
)


def discover_installed_integrations(hass: Any) -> dict[str, dict[str, Any]]:
    """Return sanitized availability metadata for known HA integrations.

    Inspects only loaded component names and optional entity IDs — never exposes
    personal hostnames, internal IPs, tokens, or credentials.
    """
    components = _loaded_components(hass)
    entity_states = _all_states(hass)

    discovered: dict[str, dict[str, Any]] = {}
    for domain, (panel_path, prefix, mode, _title, _cat) in INTEGRATION_CATALOG.items():
        has_entities = any(prefix in st.entity_id.lower() for st in entity_states)
        if domain in components or has_entities:
            discovered[domain] = {
                "available": True,
                "panel_path": panel_path,
                "entity_prefix": prefix,
                "mode": mode,
            }
    return discovered


def discover_ha_apps(
    hass: Any, max_kpis: int = 8, max_controls: int = 6
) -> list[dict[str, Any]]:
    """Discover HA Integration, Custom Panel, and Supervisor Ingress web UI apps.

    Returns sanitized app blueprints enriched with live mapped KPI entities and
    controllable service actions (switch/button/script). Zero private hostnames or tokens.
    """
    components = _loaded_components(hass)
    states = _all_states(hass)
    panels = _frontend_panels(hass)

    apps_by_id: dict[str, dict[str, Any]] = {}
    for domain, (
        panel_path,
        prefix,
        mode,
        title,
        category,
    ) in INTEGRATION_CATALOG.items():
        matched_states = [st for st in states if prefix in st.entity_id.lower()]
        if domain not in components and not matched_states:
            continue
        kpis, controls = _extract_kpis_and_controls(
            matched_states, max_kpis, max_controls
        )
        resolved_panel = (
            panel_path if (panel_path and panel_path in panels) else panel_path
        )
        source = _mode_to_source(mode)
        apps_by_id[domain] = {
            "id": domain,
            "title": title,
            "subtitle": f"{len(kpis)} live HA metrics"
            if kpis
            else f"Home Assistant {title}",
            "category": category,
            "source": source,
            "icon_key": domain,
            "ha_panel_path": resolved_panel,
            "ingress_slug": domain if source == "ha_ingress" else None,
            "entity_prefix": prefix,
            "kpis": kpis,
            "controls": controls,
        }

    # Auto-discover any extra custom panels or Supervisor Ingress add-ons.
    for path, panel in panels.items():
        clean_path = str(path).strip().strip("/")
        if not clean_path or clean_path.lower() in _IGNORED_PANEL_PATHS:
            continue
        app_id = clean_path.lower().replace("-", "_").replace("/", "_")
        if app_id in apps_by_id or any(
            a.get("ha_panel_path") == clean_path for a in apps_by_id.values()
        ):
            continue
        is_ingress = _is_ingress_panel(panel)
        title = _panel_title(panel, clean_path)
        prefix = app_id.removeprefix("hassio_ingress_")
        matched_states = [
            st for st in states if len(prefix) >= 3 and prefix in st.entity_id.lower()
        ]
        kpis, controls = _extract_kpis_and_controls(
            matched_states, max_kpis, max_controls
        )
        apps_by_id[app_id] = {
            "id": app_id,
            "title": title,
            "subtitle": "Supervisor Ingress add-on"
            if is_ingress
            else "HA Custom Panel",
            "category": "productivity",
            "source": "ha_ingress" if is_ingress else "ha_panel",
            "icon_key": "apps",
            "ha_panel_path": clean_path,
            "ingress_slug": prefix if is_ingress else None,
            "entity_prefix": prefix if matched_states else "",
            "kpis": kpis,
            "controls": controls,
        }

    return list(apps_by_id.values())


def _loaded_components(hass: Any) -> set[str]:
    config = getattr(hass, "config", None)
    return {
        str(c).split(".", 1)[0].strip().lower()
        for c in (getattr(config, "components", None) or ())
    }


def _all_states(hass: Any) -> list[Any]:
    states = getattr(hass, "states", None)
    async_all = getattr(states, "async_all", None)
    if callable(async_all):
        return list(async_all() or ())
    async_entity_ids = getattr(states, "async_entity_ids", None)
    if callable(async_entity_ids):
        return [
            types.SimpleNamespace(entity_id=str(eid), state="on", attributes={})
            for eid in (async_entity_ids() or ())
        ]
    return []


def _frontend_panels(hass: Any) -> dict[str, Any]:
    data = getattr(hass, "data", None)
    if not isinstance(data, dict):
        return {}
    panels = data.get("frontend_panels")
    return dict(panels) if isinstance(panels, dict) else {}


def _is_ingress_panel(panel: Any) -> bool:
    comp = str(getattr(panel, "component_name", "") or "").lower()
    cfg = getattr(panel, "config", None)
    if isinstance(cfg, dict) and (cfg.get("ingress") or cfg.get("addon")):
        return True
    return comp == "hassio"


def _panel_title(panel: Any, fallback_path: str) -> str:
    title = getattr(panel, "sidebar_title", None)
    if isinstance(title, str) and title.strip():
        return title.strip()
    return fallback_path.replace("-", " ").replace("_", " ").title()


def _mode_to_source(mode: str) -> str:
    if mode == "ha_ingress":
        return "ha_ingress"
    if mode == "ha_native":
        return "ha_native_only"
    if mode == "hybrid":
        return "pwa_with_ha_sensors"
    return "ha_panel"


def _extract_kpis_and_controls(
    states: list[Any],
    max_kpis: int,
    max_controls: int,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    kpis: list[dict[str, str]] = []
    controls: list[dict[str, str]] = []
    for st in states:
        eid = str(getattr(st, "entity_id", "") or "")
        if "." not in eid:
            continue
        domain = eid.split(".", 1)[0].lower()
        attrs = getattr(st, "attributes", None) or {}
        label = str(
            attrs.get("friendly_name") or eid.split(".", 1)[1].replace("_", " ").title()
        ).strip()
        raw_state = str(getattr(st, "state", "") or "").strip()
        unit = str(attrs.get("unit_of_measurement") or "").strip()
        if domain in _CONTROLLABLE_DOMAINS and len(controls) < max_controls:
            service = (
                "press"
                if domain == "button"
                else ("turn_on" if domain == "script" else "toggle")
            )
            controls.append(
                {
                    "id": eid,
                    "label": label[:32],
                    "domain": domain,
                    "service": service,
                    "entity_id": eid,
                    "icon_key": "bolt" if domain != "switch" else "toggle",
                }
            )
        elif raw_state.lower() not in _SKIP_STATES and len(kpis) < max_kpis:
            kpis.append(
                {
                    "entity_id": eid,
                    "label": label[:28],
                    "state": raw_state[:32],
                    "unit": unit[:12],
                    "domain": domain,
                }
            )
    return kpis, controls
