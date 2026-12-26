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

from .ambient_inbox import (
    AmbientActionView,
    build_spotlight_stage,
    collect_running_appliances,
    get_active_notices,
)
from .ambient_news import async_fetch_ambient_news, collect_smarthome_alerts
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
from .ambient_wallpaper_provider import async_get_wallpapers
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
    CONF_COMMUTE_DELAY_MINUTES_ENTITY,
    CONF_COMMUTE_DEPARTURES_ENTITY,
    CONF_COMMUTE_TARGET_LABEL,
    CONF_CUSTOM_WALLPAPER_URLS,
    CONF_DEVICE_ID,
    CONF_FORCE_LOCALE,
    CONF_IDLE_DIM_LEVEL,
    CONF_LINKED_MEDIA_PLAYERS,
    CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES,
    CONF_PEXELS_API_KEY,
    CONF_PIXABAY_API_KEY,
    CONF_PRIMARY_MEDIA_PLAYER,
    CONF_WALLPAPER_CATEGORY,
    CONF_WALLPAPER_INTERVAL_SECONDS,
    CONF_WALLPAPER_MODE,
    CONF_WALLPAPER_MOTION,
    CONF_WALLPAPER_TYPE,
    DATA_AMBIENT_VIEW_REGISTERED,
    DATA_COORDINATOR_MAP,
    DEFAULT_AMBIENT_DASHBOARD_PATH,
    DEFAULT_FORCE_LOCALE,
    DEFAULT_IDLE_DIM_LEVEL,
    DEFAULT_LIVE_WALLPAPER_TIMEOUT_MINUTES,
    DEFAULT_WALLPAPER_CATEGORY,
    DEFAULT_WALLPAPER_INTERVAL_SECONDS,
    DEFAULT_WALLPAPER_MODE,
    DEFAULT_WALLPAPER_MOTION,
    DEFAULT_WALLPAPER_TYPE,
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

    raw_force_loc = (
        ambient_settings.get("force_locale")
        if ambient_settings.get("force_locale") in ("de", "en")
        else (
            card_cfg.get("force_locale")
            or opts.get(CONF_FORCE_LOCALE)
            or DEFAULT_FORCE_LOCALE
        )
    )
    force_locale = (
        str(raw_force_loc).strip().lower()
        if str(raw_force_loc).strip().lower() in ("auto", "de", "en")
        else DEFAULT_FORCE_LOCALE
    )
    effective_locale = (
        force_locale
        if force_locale in ("de", "en")
        else str(getattr(hass.config, "language", "en") or "en")
    )
    is_de = effective_locale.lower().startswith("de")
    wallpaper_motion = bool(
        card_cfg.get(
            "wallpaper_motion",
            ambient_settings.get(
                "wallpaper_motion",
                opts.get(CONF_WALLPAPER_MOTION, DEFAULT_WALLPAPER_MOTION),
            ),
        )
    )

    warning = resolve_warning(hass, warning_eid)
    weather = resolve_weather(
        hass, weather_eid, rain_eid, warning, card_cfg.get("location_label")
    )
    commute_target = card_cfg.get("commute_target_label") or opts.get(
        CONF_COMMUTE_TARGET_LABEL
    )
    commute_delay_min_eid = card_cfg.get("commute_delay_minutes_entity") or opts.get(
        CONF_COMMUTE_DELAY_MINUTES_ENTITY
    )
    commute_dep_eid = (
        card_cfg.get("commute_departures_entity")
        or opts.get(CONF_COMMUTE_DEPARTURES_ENTITY)
        or (
            card_transit[0]
            if isinstance(card_transit, list)
            and card_transit
            and card_transit[0] != commute_eid
            else (
                transit_opts[0]
                if transit_opts and transit_opts[0] != commute_eid
                else None
            )
        )
    )
    commute = resolve_commute(
        hass,
        commute_eid,
        card_cfg.get("commute_delay_entity"),
        card_cfg.get("commute_cancel_entity"),
        card_cfg.get("commute_label"),
        target_label=commute_target,
        delay_minutes_eid=commute_delay_min_eid,
        departures_eid=commute_dep_eid,
        is_de=is_de,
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
    show_alerts = bool(card_cfg.get("show_alerts", True))
    alerts = collect_smarthome_alerts(hass, german=is_de) if show_alerts else []
    for al in alerts[:2]:
        insights.append(
            {
                "category": "SMART HOME ALERT",
                "icon": "⚠️",
                "title": al["title"],
                "subtitle": al["detail"],
                "accent_hex": "#F87171" if al["severity"] == "critical" else "#FBBF24",
            }
        )
    enable_news = bool(
        card_cfg.get("enable_news", opts.get("ambient_enable_news", False))
    )
    news_items = await async_fetch_ambient_news(
        hass,
        enabled=enable_news,
        topics=list(card_cfg.get("news_topics") or ["TOP", "TECHNOLOGY"]),
        custom_query=str(card_cfg.get("news_query") or ""),
        custom_rss_urls=list(card_cfg.get("news_rss_urls") or []),
    )
    for ni in news_items[:3]:
        insights.append(
            {
                "category": ni["category"],
                "icon": "📰",
                "title": ni["title"],
                "subtitle": ni["source"],
                "accent_hex": ni["accent"],
                "qr_url": ni["qr_url"],
                "qr_caption": "Scan",
            }
        )
    kpis: list[str] = []
    if energy["watts"] is not None:
        kpis.append(f"⚡ {energy['watts']} {energy['unit']}")
    kpis.append(f"💡 {energy['lights_count']}")
    if commute:
        kpis.append(f"🚆 {commute['formatted']}")
    if media:
        kpis.append(f"🎵 {media['title'][:26]}")

    wp_type = str(opts.get(CONF_WALLPAPER_TYPE, DEFAULT_WALLPAPER_TYPE))
    wp_mode = str(opts.get(CONF_WALLPAPER_MODE, DEFAULT_WALLPAPER_MODE))
    wp_cat = str(opts.get(CONF_WALLPAPER_CATEGORY, DEFAULT_WALLPAPER_CATEGORY))
    wp_interval = int(
        opts.get(CONF_WALLPAPER_INTERVAL_SECONDS, DEFAULT_WALLPAPER_INTERVAL_SECONDS)
    )
    live_timeout_min = int(
        opts.get(
            CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES,
            DEFAULT_LIVE_WALLPAPER_TIMEOUT_MINUTES,
        )
    )
    idle_dim_level = float(opts.get(CONF_IDLE_DIM_LEVEL, DEFAULT_IDLE_DIM_LEVEL))
    custom_raw = opts.get(CONF_CUSTOM_WALLPAPER_URLS) or ambient_settings.get(
        "custom_url"
    )
    wallpapers, wallpaper_meta = await async_get_wallpapers(
        wallpaper_type=wp_type,
        wallpaper_mode=wp_mode,
        wallpaper_category=wp_cat,
        weather_condition=weather.get("condition"),
        warning=warning,
        hour=local_now.hour,
        pixabay_api_key=str(opts.get(CONF_PIXABAY_API_KEY, "")),
        pexels_api_key=str(opts.get(CONF_PEXELS_API_KEY, "")),
        custom_urls=custom_raw,
        card_wallpapers=_normalize_wallpapers(
            list(card_cfg.get("wallpapers") or []),
            ambient_settings.get("custom_url"),
        ),
    )
    settings = {
        **ambient_settings,
        "interval_seconds": wp_interval,
        "dim_level": idle_dim_level,
        "wallpaper_type": wp_type,
        "wallpaper_mode": wp_mode,
        "wallpaper_category": wp_cat,
        "live_wallpaper_timeout_minutes": live_timeout_min,
        "primary_media_player": primary_mp,
        "linked_media_players": linked_mps,
        "media_entities": media_entities,
        "ambient_dashboard_path": str(
            opts.get(CONF_AMBIENT_DASHBOARD_PATH, DEFAULT_AMBIENT_DASHBOARD_PATH)
        ),
        "force_locale": force_locale,
        "wallpaper_motion": wallpaper_motion,
    }
    active_notices = get_active_notices(
        hass, living_room_privacy=bool(settings.get("living_room_chat_privacy", True))
    )
    appliances = collect_running_appliances(hass)
    spotlight_stage = build_spotlight_stage(
        notices=active_notices,
        appliances=appliances,
        insights=insights,
        kpis=kpis,
        settings=settings,
        local_hour=local_now.hour,
    )

    return {
        "ok": True,
        "scenario": scenario,
        "is_auto": is_auto,
        "weather": weather,
        "commute": commute,
        "energy": energy,
        "media": media,
        "active_notices": active_notices,
        "appliances": appliances,
        "spotlight_stage": spotlight_stage,
        "insights": insights,
        "alerts": alerts,
        "news_items": news_items,
        "kpis": spotlight_stage["status_pills"],
        "wallpapers": wallpapers,
        "wallpaper_config": wallpaper_meta,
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


class WallpaperCurrentView(HomeAssistantView):
    """Authenticated REST endpoint GET /api/smarthome_launcher/wallpaper.

    Returns JSON `{current, wallpapers, config}` or `?format=redirect` (302 to current image).
    """

    url = f"/api/{DOMAIN}/wallpaper"
    name = f"api:{DOMAIN}:wallpaper"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        snapshot = await async_build_ambient_snapshot(
            hass,
            device_id=request.query.get("device_id") or None,
            entry_id=request.query.get("entry_id") or None,
        )
        wallpapers = snapshot.get("wallpapers") or []
        if request.query.get("format") == "redirect":
            target = next(
                (
                    w["url"]
                    for w in wallpapers
                    if w.get("media_type") != "video" and w.get("url")
                ),
                None,
            ) or (wallpapers[0]["url"] if wallpapers else None)
            if target:
                raise web.HTTPFound(location=target)
            return web.Response(status=404, text="No wallpaper available")
        return self.json(
            {
                "ok": True,
                "current": wallpapers[0] if wallpapers else None,
                "wallpapers": wallpapers,
                "config": snapshot.get("wallpaper_config") or {},
            }
        )


def async_register_ambient_http_view(hass: HomeAssistant) -> None:
    """Idempotently register ambient HTTP views and notify call_service inbox listener."""
    from .ambient_inbox import register_ambient_notify_listener
    from .ha_apps_api import async_register_ha_apps_http_view

    async_register_ha_apps_http_view(hass)
    if hass.data.get(DATA_AMBIENT_VIEW_REGISTERED):
        return
    if getattr(hass, "http", None) is not None:
        hass.http.register_view(AmbientSnapshotView())
        hass.http.register_view(AmbientActionView())
        hass.http.register_view(WallpaperCurrentView())
    register_ambient_notify_listener(hass)
    hass.data[DATA_AMBIENT_VIEW_REGISTERED] = True
