"""Dynamic multi-source static & live video wallpaper provider for HA Screensaver.

Supports:
- Live video wallpapers via Pixabay Video API (primary) and Pexels Video API (optional).
- Rotating static landscape pool via Bing Daily 4K, Picsum, and curated fallbacks.
- Selection modes: `random`, `category`, and `live_weather` (mapped from HA DWD weather).
- Zero API key leakage & automatic graceful fallback to rotating static images.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Any

import aiohttp

from .const import (
    DEFAULT_WALLPAPER_CATEGORY,
    DEFAULT_WALLPAPER_MODE,
    DEFAULT_WALLPAPER_TYPE,
    WALLPAPER_CATEGORIES,
    WALLPAPER_MODES,
    WALLPAPER_TYPES,
)

_LOGGER = logging.getLogger(__name__)
_CACHE_TTL_SECONDS = 1800.0
_CACHE: dict[str, tuple[float, list[dict[str, str]]]] = {}
_HEADERS = {"User-Agent": "SmartHomeLauncher-HA/1.0 (Android TV Ambient Screensaver)"}

CURATED_STATIC_WALLPAPERS: list[dict[str, str]] = [
    {"url": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85", "title": "Yosemite Valley Mist", "source": "Curated 4K", "theme": "nature"},
    {"url": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85", "title": "Alpine Peaks & Clouds", "source": "Curated 4K", "theme": "cloudy"},
    {"url": "https://images.unsplash.com/photo-1511497584788-87676104235f?auto=format&fit=crop&w=1920&q=85", "title": "Forest Morning Fog", "source": "Curated 4K", "theme": "fog"},
    {"url": "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1920&q=85", "title": "Highland Valley Glow", "source": "Curated 4K", "theme": "sunny"},
    {"url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1920&q=85", "title": "Tropical Sunset Horizon", "source": "Curated 4K", "theme": "ocean"},
    {"url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85", "title": "Orbital Earth Night Lights", "source": "NASA / Curated", "theme": "space"},
    {"url": "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1920&q=85", "title": "Starry Night Snow Peaks", "source": "Curated 4K", "theme": "snowy"},
    {"url": "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=1920&q=85", "title": "Metropolitan Twilight", "source": "Curated 4K", "theme": "rainy"},
    {"url": "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1920&q=85", "title": "Mountain Lake Reflection", "source": "Curated 4K", "theme": "mountains"},
    {"url": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=1920&q=85", "title": "Sunlit Deep Forest", "source": "Curated 4K", "theme": "forest"},
    {"url": "https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?auto=format&fit=crop&w=1920&q=85", "title": "Rain Drops on Glass", "source": "Curated 4K", "theme": "rainy"},
    {"url": "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1920&q=85", "title": "Dramatic Storm Clouds", "source": "Curated 4K", "theme": "pouring"},
]

WEATHER_QUERY_MAP: dict[str, tuple[str, str]] = {
    "rainy": ("rain window night loop", "Regen"),
    "pouring": ("heavy rain storm clouds", "Starkregen"),
    "lightning": ("lightning thunderstorm night", "Gewitter"),
    "lightning-rainy": ("thunderstorm rain clouds", "Gewitter"),
    "snowy": ("snow falling winter forest", "Schnee"),
    "snowy-rainy": ("winter mist mountains", "Schneeregen"),
    "fog": ("misty forest fog morning", "Nebel"),
    "cloudy": ("dramatic clouds mountains", "Bewölkt"),
    "partlycloudy": ("sunlight clouds mountains", "Leicht bewölkt"),
    "sunny": ("sunny alpine lake nature", "Sonnig"),
    "clear-night": ("milky way starry night", "Sternenklar"),
    "windy": ("ocean waves wind coast", "Windig"),
    "windy-variant": ("windy forest clouds", "Windig"),
    "hail": ("storm clouds rain", "Hagel"),
}

CATEGORY_QUERY_MAP: dict[str, tuple[str, str]] = {
    "nature": ("nature landscape loop", "Natur"),
    "mountains": ("alpine mountains clouds", "Berge"),
    "ocean": ("ocean waves beach sunset", "Ozean"),
    "forest": ("forest sunlight mist", "Wald"),
    "space": ("earth space nebula stars", "Weltraum"),
    "city": ("city night lights skyline", "Stadt"),
    "night": ("aurora starry night sky", "Nacht"),
    "cozy": ("fireplace rain window cozy", "Gemütlich"),
    "abstract": ("abstract ambient gradient loop", "Abstrakt"),
}


def build_wallpaper_query(
    mode: str,
    category: str = DEFAULT_WALLPAPER_CATEGORY,
    weather_condition: str | None = None,
    warning: str | None = None,
    hour: int = 12,
) -> tuple[str, str, str]:
    """Return `(query, theme_key, reason_label)` for the active wallpaper mode."""
    norm_mode = mode if mode in WALLPAPER_MODES else DEFAULT_WALLPAPER_MODE
    norm_cat = category if category in WALLPAPER_CATEGORIES else DEFAULT_WALLPAPER_CATEGORY

    if norm_mode == "category":
        q, lbl = CATEGORY_QUERY_MAP[norm_cat]
        return (q, norm_cat, lbl)

    if norm_mode == "live_weather":
        cond = (weather_condition or "").strip().lower()
        warn_low = (warning or "").strip().lower()
        if any(k in warn_low for k in ("gewitter", "sturm", "thunder", "storm")):
            return ("lightning thunderstorm night", "lightning", f"DWD: {warning}")
        if any(k in warn_low for k in ("starkregen", "dauerregen", "heavy rain")):
            return ("rain window night loop", "rainy", f"DWD: {warning}")
        if any(k in warn_low for k in ("schnee", "snow", "glätte")):
            return ("snow falling winter forest", "snowy", f"DWD: {warning}")
        if cond in WEATHER_QUERY_MAP:
            q, lbl = WEATHER_QUERY_MAP[cond]
            return (q, cond, f"Live-Wetter: {lbl}")
        if hour >= 21 or hour < 5:
            return ("aurora starry night sky", "night", "Nacht-Stimmung")
        if 5 <= hour < 9:
            return ("sunrise mist mountains", "nature", "Morgenstimmung")
        if 17 <= hour < 21:
            return ("sunset golden hour lake", "nature", "Abendstimmung")
        return ("nature landscape loop", "nature", "Live-Wetter")

    # random mode
    chosen_cat = random.choice(WALLPAPER_CATEGORIES)
    q, lbl = CATEGORY_QUERY_MAP[chosen_cat]
    return (q, f"random_{chosen_cat}", f"Zufall: {lbl}")


def _parse_custom_urls(raw: Any) -> list[dict[str, str]]:
    if not raw:
        return []
    text = raw if isinstance(raw, str) else "\n".join(str(x) for x in raw if x)
    items: list[dict[str, str]] = []
    for part in text.replace(",", "\n").splitlines():
        u = part.strip()
        if not u.startswith(("http://", "https://")):
            continue
        is_video = any(u.lower().split("?")[0].endswith(ext) for ext in (".mp4", ".webm"))
        items.append(
            {
                "url": u,
                "media_type": "video" if is_video else "image",
                "title": "Custom Wallpaper",
                "source": "Custom URL",
            }
        )
    return items


async def _fetch_pixabay_videos(
    session: aiohttp.ClientSession,
    api_key: str,
    query: str,
    reason: str,
    theme: str,
) -> list[dict[str, str]]:
    if not api_key:
        return []
    items: list[dict[str, str]] = []
    params = {
        "key": api_key,
        "q": query,
        "video_type": "film",
        "safesearch": "true",
        "per_page": 10,
    }
    try:
        async with session.get(
            "https://pixabay.com/api/videos/", params=params, headers=_HEADERS
        ) as resp:
            if resp.status != 200:
                return []
            data = await resp.json(content_type=None)
            for hit in data.get("hits") or []:
                videos = hit.get("videos") or {}
                chosen = videos.get("large") or videos.get("medium") or videos.get("small") or {}
                v_url = str(chosen.get("url") or "")
                if not v_url.startswith("https://"):
                    continue
                if int(chosen.get("width") or 0) < int(chosen.get("height") or 0):
                    continue
                thumb = str(chosen.get("thumbnail") or "")
                tags = str(hit.get("tags") or "Live Wallpaper").split(",")[0].strip().title()
                entry: dict[str, str] = {
                    "url": v_url,
                    "media_type": "video",
                    "title": tags[:70] or "Pixabay Loop",
                    "source": "Pixabay Video",
                    "reason": reason,
                    "theme": theme,
                }
                if thumb.startswith("https://"):
                    entry["poster_url"] = thumb
                items.append(entry)
    except Exception as exc:  # noqa: BLE001
        _LOGGER.debug("Pixabay video harvest skipped: %s", exc)
    return items[:8]


async def _fetch_pexels_videos(
    session: aiohttp.ClientSession,
    api_key: str,
    query: str,
    reason: str,
    theme: str,
) -> list[dict[str, str]]:
    if not api_key:
        return []
    items: list[dict[str, str]] = []
    params = {"query": query, "orientation": "landscape", "per_page": 8}
    try:
        async with session.get(
            "https://api.pexels.com/videos/search",
            params=params,
            headers={**_HEADERS, "Authorization": api_key},
        ) as resp:
            if resp.status != 200:
                return []
            data = await resp.json(content_type=None)
            for vid in data.get("videos") or []:
                files = [
                    f for f in (vid.get("video_files") or [])
                    if isinstance(f, dict) and str(f.get("file_type") or "").startswith("video/mp4")
                    and int(f.get("width") or 0) >= 1280
                ]
                files.sort(key=lambda f: abs(int(f.get("width") or 0) - 1920))
                if not files:
                    continue
                v_url = str(files[0].get("link") or "")
                if not v_url.startswith("https://"):
                    continue
                poster = str(vid.get("image") or "")
                entry: dict[str, str] = {
                    "url": v_url,
                    "media_type": "video",
                    "title": f"Pexels {reason}",
                    "source": "Pexels Video",
                    "reason": reason,
                    "theme": theme,
                }
                if poster.startswith("https://"):
                    entry["poster_url"] = poster
                items.append(entry)
    except Exception as exc:  # noqa: BLE001
        _LOGGER.debug("Pexels video harvest skipped: %s", exc)
    return items[:8]


async def _fetch_bing_wallpapers(session: aiohttp.ClientSession) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for idx in (0, 8):
        try:
            url = f"https://www.bing.com/HPImageArchive.aspx?format=js&idx={idx}&n=8&mkt=de-DE"
            async with session.get(url, headers=_HEADERS) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json(content_type=None)
                for img in data.get("images") or []:
                    rel = str(img.get("url") or "")
                    if not rel:
                        continue
                    full_url = f"https://www.bing.com{rel}" if rel.startswith("/") else rel
                    title = str(img.get("title") or img.get("copyright") or "Bing Daily")
                    items.append(
                        {
                            "url": full_url,
                            "media_type": "image",
                            "title": title[:80],
                            "source": "Bing Daily 4K",
                        }
                    )
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Bing harvest (idx=%s) skipped: %s", idx, exc)
    return items


async def _fetch_picsum_wallpapers(session: aiohttp.ClientSession) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    page = random.randint(1, 10)
    try:
        async with session.get(
            f"https://picsum.photos/v2/list?page={page}&limit=20", headers=_HEADERS
        ) as resp:
            if resp.status != 200:
                return []
            for entry in await resp.json(content_type=None):
                w = int(entry.get("width") or 0)
                h = int(entry.get("height") or 0)
                eid = str(entry.get("id") or "")
                if not eid or w <= h:
                    continue
                items.append(
                    {
                        "url": f"https://picsum.photos/id/{eid}/1920/1080",
                        "media_type": "image",
                        "title": str(entry.get("author") or "Curated Photo")[:60],
                        "source": "Picsum HD",
                    }
                )
    except Exception as exc:  # noqa: BLE001
        _LOGGER.debug("Picsum harvest skipped: %s", exc)
    return items[:12]


async def async_get_wallpapers(
    *,
    wallpaper_type: str = DEFAULT_WALLPAPER_TYPE,
    wallpaper_mode: str = DEFAULT_WALLPAPER_MODE,
    wallpaper_category: str = DEFAULT_WALLPAPER_CATEGORY,
    weather_condition: str | None = None,
    warning: str | None = None,
    hour: int = 12,
    pixabay_api_key: str = "",
    pexels_api_key: str = "",
    custom_urls: Any = None,
    card_wallpapers: list[dict[str, str]] | None = None,
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Fetch rotating static images and (optionally) live video loops with graceful fallback."""
    wp_type = wallpaper_type if wallpaper_type in WALLPAPER_TYPES else DEFAULT_WALLPAPER_TYPE
    query, theme, reason = build_wallpaper_query(
        wallpaper_mode, wallpaper_category, weather_condition, warning, hour
    )
    custom = _parse_custom_urls(custom_urls)
    card_items = [
        {**w, "media_type": str(w.get("media_type") or "image")}
        for w in (card_wallpapers or [])
        if isinstance(w, dict) and str(w.get("url") or "").startswith(("http://", "https://"))
    ]

    cache_key = f"{wp_type}:{theme}:{int(bool(pixabay_api_key))}:{int(bool(pexels_api_key))}"
    now = time.monotonic()
    cached = _CACHE.get(cache_key)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS and cached[1]:
        fetched = list(cached[1])
    else:
        fetched = []
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5.0)) as session:
            tasks: list[Any] = []
            if wp_type == "live":
                tasks.append(_fetch_pixabay_videos(session, pixabay_api_key.strip(), query, reason, theme))
                tasks.append(_fetch_pexels_videos(session, pexels_api_key.strip(), query, reason, theme))
            # Always include static rotating pool as primary (static) or power-save/error fallback (live)
            tasks.append(_fetch_bing_wallpapers(session))
            tasks.append(_fetch_picsum_wallpapers(session))
            for result in await asyncio.gather(*tasks, return_exceptions=True):
                if isinstance(result, list):
                    fetched.extend(result)

        # Ensure rich multi-image static fallback even offline / without API keys
        matched = [{**w, "media_type": "image", "reason": reason} for w in CURATED_STATIC_WALLPAPERS if w.get("theme") == theme]
        rest = [{**w, "media_type": "image"} for w in CURATED_STATIC_WALLPAPERS if w.get("theme") != theme]
        fetched.extend(matched + rest)

        deduped: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in fetched:
            u = item.get("url", "")
            if u and u not in seen:
                seen.add(u)
                deduped.append(item)
        fetched = deduped
        _CACHE[cache_key] = (now, fetched)

    combined: list[dict[str, str]] = []
    seen_all: set[str] = set()
    for item in [*custom, *card_items, *fetched]:
        u = item.get("url", "")
        if u and u not in seen_all:
            seen_all.add(u)
            combined.append(item)

    meta = {
        "type": wp_type,
        "mode": wallpaper_mode if wallpaper_mode in WALLPAPER_MODES else DEFAULT_WALLPAPER_MODE,
        "category": wallpaper_category if wallpaper_category in WALLPAPER_CATEGORIES else DEFAULT_WALLPAPER_CATEGORY,
        "effective_query": query,
        "reason": reason,
        "has_live_videos": str(any(i.get("media_type") == "video" for i in combined)).lower(),
    }
    return combined, meta
