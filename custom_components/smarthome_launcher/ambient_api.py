"""SSoT Ambient Snapshot API (WebSocket + REST) for Smart Home Launcher."""

from __future__ import annotations

import logging
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .ambient_snapshot_helpers import (
    PAUSED_GRACE_SECONDS,
    dedupe_entities,
    read_state_value,
    resolve_active_media,
    resolve_commute,
    resolve_energy,
    resolve_scenario,
    resolve_warning,
    resolve_weather,
)
from .const import (
    CONF_AMBIENT_DASHBOARD_PATH,
    CONF_BRIEFING_CALENDARS,
    CONF_BRIEFING_ENERGY_ENTITY,
    CONF_BRIEFING_EXCLUDED_LIGHTS,
    CONF_BRIEFING_MEDIA_ENTITIES,
    CONF_BRIEFING_PRECIP_ENTITY,
    CONF_BRIEFING_TRANSIT_ENTITIES,
    CONF_BRIEFING_WARNING_ENTITY,
    CONF_BRIEFING_WEATHER_ENTITY,
    CONF_DEVICE_ID,
    CONF_LINKED_MEDIA_PLAYERS,
    CONF_PRIMARY_MEDIA_PLAYER,
    DATA_AMBIENT_VIEW_REGISTERED,
    DATA_COORDINATOR_MAP,
    DEFAULT_AMBIENT_DASHBOARD_PATH,
    DOMAIN,
)
from .ws_sync import async_load_ambient_settings

_LOGGER = logging.getLogger(__name__)

LOVELACE_SCREENSAVER_KEY = "lovelace.dashboard_tv_screensaver"
_AMBIENT_CARD_TYPES = frozenset(
    {"custom:smarthome-launcher-ambient-card", "custom:hermes-tv-ambient-card"}
)

__all__ = [
    "LOVELACE_SCREENSAVER_KEY",
    "PAUSED_GRACE_SECONDS",
    "AmbientSnapshotView",
    "async_build_ambient_snapshot",
    "async_register_ambient_http_view",
]


def _resolve_coordinator(
    hass: HomeAssistant,
    device_id: str | None = None,
    entry_id: str | None = None,
) -> Any | None:
    coords = hass.data.get(DATA_COORDINATOR_MAP, {})
    if entry_id and entry_id in coords:
        return coords[entry_id]
    if device_id:
        for coord in coords.values():
            if (
                coord.config_entry.data.get(CONF_DEVICE_ID) == device_id
                or coord.data.device_id == device_id
            ):
                return coord
    return next(iter(coords.values()), None)


async def _async_load_dashboard_card_config(hass: HomeAssistant) -> dict[str, Any]:
    """Load card config from lovelace.dashboard_tv_screensaver if present."""
    try:
        store: Store[dict[str, Any]] = Store(hass, 1, LOVELACE_SCREENSAVER_KEY)
        raw = await store.async_load()
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Could not read %s: %s", LOVELACE_SCREENSAVER_KEY, err)
        return {}
    if not isinstance(raw, dict):
        return {}
    cfg = raw.get("config") if isinstance(raw.get("config"), dict) else raw
    views = cfg.get("views") if isinstance(cfg.get("views"), list) else []
    ordered_views = sorted(
        (v for v in views if isinstance(v, dict)),
        key=lambda v: 0 if v.get("path") == "ambient" else 1,
    )
    for view in ordered_views:
        cards = view.get("cards") if isinstance(view.get("cards"), list) else []
        for card in cards:
            if isinstance(card, dict) and card.get("type") in _AMBIENT_CARD_TYPES:
                return dict(card)
        for card in cards:
            if isinstance(card, dict):
                return dict(card)
    return {}


def _device_media_player_entity(hass: HomeAssistant, coord: Any | None) -> str | None:
    if coord is None:
        return None
    try:
        registry = er.async_get(hass)
        for ent in er.async_entries_for_config_entry(
            registry, coord.config_entry.entry_id
        ):
            if ent.domain == "media_player" and not ent.disabled:
                return ent.entity_id
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Entity registry lookup skipped: %s", err)
    return None


def _collect_insights(
    hass: HomeAssistant,
    warning: str | None,
    location: str,
    commute: dict[str, Any] | None,
    calendars: list[str],
) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    if warning:
        insights.append(
            {
                "category": "WEATHER WARNING",
                "icon": "⚠️",
                "title": warning,
                "subtitle": location,
            }
        )
    if commute and (commute["delayed"] or commute["cancelled"]):
        insights.append(
            {
                "category": "COMMUTE",
                "icon": "🚆",
                "title": commute["formatted"],
                "subtitle": "Transit alert",
            }
        )
    for cal_eid in calendars[:4]:
        cal_st = hass.states.get(cal_eid)
        msg = cal_st.attributes.get("message") if cal_st else None
        if isinstance(msg, str) and msg.strip():
            insights.append(
                {
                    "category": "CALENDAR",
                    "icon": "📅",
                    "title": msg.strip(),
                    "subtitle": str(cal_st.attributes.get("start_time") or ""),
                }
            )
    return insights


def _normalize_wallpapers(
    raw_walls: list[Any], custom_url: str | None
) -> list[dict[str, str]]:
    wallpapers: list[dict[str, str]] = []
    for wp in raw_walls:
        if isinstance(wp, str) and wp.strip():
            wallpapers.append({"url": wp.strip(), "title": "", "source": ""})
        elif isinstance(wp, dict) and wp.get("url"):
            wallpapers.append(
                {
                    "url": str(wp["url"]),
                    "title": str(wp.get("title") or ""),
                    "source": str(wp.get("source") or ""),
                }
            )
    if not wallpapers and custom_url:
        wallpapers.append({"url": str(custom_url), "title": "", "source": "Custom"})
    return wallpapers


async def async_build_ambient_snapshot(
    hass: HomeAssistant,
    *,
    device_id: str | None = None,
    entry_id: str | None = None,
    mode_override: str | None = None,
) -> dict[str, Any]:
    """Build the SSoT Ambient Snapshot merging dashboard config and entry options."""
    now = dt_util.utcnow()
    local_now = dt_util.now()
    coord = _resolve_coordinator(hass, device_id=device_id, entry_id=entry_id)
    opts = dict(coord.config_entry.options) if coord is not None else {}
    card_cfg = await _async_load_dashboard_card_config(hass)
    ambient_settings = await async_load_ambient_settings(hass)

    primary_mp = opts.get(CONF_PRIMARY_MEDIA_PLAYER)
    linked_mps = list(opts.get(CONF_LINKED_MEDIA_PLAYERS) or [])
    media_entities = dedupe_entities(
        [
            primary_mp,
            *linked_mps,
            _device_media_player_entity(hass, coord),
            *(card_cfg.get("media_entities") or []),
            *(opts.get(CONF_BRIEFING_MEDIA_ENTITIES) or []),
        ]
    )

    weather_eid = card_cfg.get("weather_entity") or opts.get(
        CONF_BRIEFING_WEATHER_ENTITY
    )
    rain_eid = (
        card_cfg.get("rain_entity")
        or card_cfg.get("precipitation_entity")
        or opts.get(CONF_BRIEFING_PRECIP_ENTITY)
    )
    warning_eid = card_cfg.get("warning_entity") or opts.get(
        CONF_BRIEFING_WARNING_ENTITY
    )
    power_eid = (
        card_cfg.get("power_entity")
        or card_cfg.get("energy_entity")
        or opts.get(CONF_BRIEFING_ENERGY_ENTITY)
    )
    transit_opts = list(opts.get(CONF_BRIEFING_TRANSIT_ENTITIES) or [])
    card_transit = card_cfg.get("transit_entities")
    commute_eid = card_cfg.get("commute_entity") or (
        card_transit[0]
        if isinstance(card_transit, list) and card_transit
        else (transit_opts[0] if transit_opts else None)
    )
    excluded_lights = dedupe_entities(
        [
            *(card_cfg.get("excluded_lights") or []),
            *(opts.get(CONF_BRIEFING_EXCLUDED_LIGHTS) or []),
        ]
    )
    calendars = dedupe_entities(
        [
            *(card_cfg.get("calendar_entities") or []),
            *(opts.get(CONF_BRIEFING_CALENDARS) or []),
        ]
    )

    warning = resolve_warning(hass, warning_eid)
    weather = resolve_weather(
        hass, weather_eid, rain_eid, warning, card_cfg.get("location_label")
    )
    commute = resolve_commute(
        hass,
        commute_eid,
        card_cfg.get("commute_delay_entity"),
        card_cfg.get("commute_cancel_entity"),
        card_cfg.get("commute_label"),
    )
    energy = resolve_energy(hass, power_eid, excluded_lights)
    media = resolve_active_media(hass, media_entities, now)

    manual_mode = mode_override or (
        read_state_value(hass, card_cfg.get("mode_helper_entity"))
        or card_cfg.get("mode")
    )
    scenario, is_auto = resolve_scenario(
        manual_mode,
        has_media=media is not None,
        has_warning=bool(warning),
        hour=local_now.hour,
        watts=energy["watts"],
    )

    insights = _collect_insights(hass, warning, weather["location"], commute, calendars)
    kpis: list[str] = []
    if energy["watts"] is not None:
        kpis.append(f"⚡ {energy['watts']} {energy['unit']}")
    kpis.append(f"💡 {energy['lights_count']}")
    if commute:
        kpis.append(f"🚆 {commute['formatted']}")
    if media:
        kpis.append(f"🎵 {media['title'][:26]}")

    wallpapers = _normalize_wallpapers(
        list(card_cfg.get("wallpapers") or []),
        ambient_settings.get("custom_url"),
    )
    settings = {
        **ambient_settings,
        "primary_media_player": primary_mp,
        "linked_media_players": linked_mps,
        "media_entities": media_entities,
        "ambient_dashboard_path": str(
            opts.get(CONF_AMBIENT_DASHBOARD_PATH, DEFAULT_AMBIENT_DASHBOARD_PATH)
        ),
    }

    return {
        "ok": True,
        "scenario": scenario,
        "is_auto": is_auto,
        "weather": weather,
        "commute": commute,
        "energy": energy,
        "media": media,
        "insights": insights,
        "kpis": kpis,
        "wallpapers": wallpapers,
        "settings": settings,
    }


class AmbientSnapshotView(HomeAssistantView):
    """Authenticated REST endpoint GET /api/smarthome_launcher/ambient_snapshot."""

    url = f"/api/{DOMAIN}/ambient_snapshot"
    name = f"api:{DOMAIN}:ambient_snapshot"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        snapshot = await async_build_ambient_snapshot(
            hass,
            device_id=request.query.get("device_id") or None,
            entry_id=request.query.get("entry_id") or None,
            mode_override=request.query.get("mode") or None,
        )
        return self.json(snapshot)


def async_register_ambient_http_view(hass: HomeAssistant) -> None:
    """Idempotently register the ambient snapshot and HA apps REST HTTP views."""
    from .ha_apps_api import async_register_ha_apps_http_view

    async_register_ha_apps_http_view(hass)
    if getattr(hass, "http", None) is None or hass.data.get(
        DATA_AMBIENT_VIEW_REGISTERED
    ):
        return
    hass.http.register_view(AmbientSnapshotView())
    hass.data[DATA_AMBIENT_VIEW_REGISTERED] = True
