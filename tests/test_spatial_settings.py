"""Tests for spatial_depth_mode sanitization in ambient settings."""

from __future__ import annotations

from custom_components.smarthome_launcher.ws_sync import (
    DEFAULT_AMBIENT_SETTINGS,
    sanitize_ambient_settings,
)


def test_default_spatial_depth_mode_is_subtle() -> None:
    assert DEFAULT_AMBIENT_SETTINGS["spatial_depth_mode"] == "subtle"
    assert sanitize_ambient_settings(None)["spatial_depth_mode"] == "subtle"


def test_spatial_depth_mode_sanitization_and_aliases() -> None:
    assert sanitize_ambient_settings({"spatial_depth_mode": "off"})["spatial_depth_mode"] == "off"
    assert sanitize_ambient_settings({"spatial_depth_mode": "none"})["spatial_depth_mode"] == "off"
    assert sanitize_ambient_settings({"spatial_depth_mode": "cinema"})["spatial_depth_mode"] == "cinema"
    assert sanitize_ambient_settings({"spatial_depth_mode": "CINEMATIC"})["spatial_depth_mode"] == "cinema"
    assert sanitize_ambient_settings({"spatial_depth_mode": "invalid"})["spatial_depth_mode"] == "subtle"
