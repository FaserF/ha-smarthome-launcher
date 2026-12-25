"""Unit tests for ambient_wallpaper_provider (DWD live weather, categories, fallback)."""

from __future__ import annotations

import asyncio
from unittest.mock import patch

from custom_components.smarthome_launcher.ambient_wallpaper_provider import (
    CURATED_STATIC_WALLPAPERS,
    async_get_wallpapers,
    build_wallpaper_query,
)


def test_build_wallpaper_query_live_weather_dwd_rain_warning() -> None:
    query, theme, reason = build_wallpaper_query(
        mode="live_weather",
        weather_condition="cloudy",
        warning="DAUERREGEN",
    )
    assert "rain" in query
    assert theme == "rainy"
    assert "DAUERREGEN" in reason


def test_build_wallpaper_query_live_weather_condition() -> None:
    query, theme, reason = build_wallpaper_query(
        mode="live_weather",
        weather_condition="snowy",
    )
    assert "snow" in query
    assert theme == "snowy"
    assert "Schnee" in reason


def test_build_wallpaper_query_category() -> None:
    query, theme, reason = build_wallpaper_query(mode="category", category="space")
    assert "space" in query
    assert theme == "space"
    assert reason == "Weltraum"


def test_async_get_wallpapers_fallback_when_no_api_keys() -> None:
    async def _run() -> None:
        with (
            patch(
                "custom_components.smarthome_launcher.ambient_wallpaper_provider._fetch_bing_wallpapers",
                return_value=[],
            ),
            patch(
                "custom_components.smarthome_launcher.ambient_wallpaper_provider._fetch_picsum_wallpapers",
                return_value=[],
            ),
        ):
            items, meta = await async_get_wallpapers(
                wallpaper_type="live",
                wallpaper_mode="live_weather",
                weather_condition="rainy",
                pixabay_api_key="",
                pexels_api_key="",
            )
            assert len(items) >= len(CURATED_STATIC_WALLPAPERS)
            assert all(i["media_type"] == "image" for i in items)
            assert meta["type"] == "live"
            assert meta["has_live_videos"] == "false"

    asyncio.run(_run())
