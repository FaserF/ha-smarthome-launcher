"""Pytest configuration for Smart Home Launcher tests (HA 2026.12+ shims)."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component


def pytest_configure() -> None:
    """Inject HA 2026.12+ and optional camera shims for headless tests."""
    import sys
    import types

    from homeassistant.components import http

    if not hasattr(http, "HomeAssistantHTTP"):
        http.HomeAssistantHTTP = object  # type: ignore[attr-defined]
    if "turbojpeg" not in sys.modules:
        try:
            import turbojpeg  # noqa: F401
        except ImportError:
            stub = types.ModuleType("turbojpeg")
            stub.TurboJPEG = object  # type: ignore[attr-defined]
            sys.modules["turbojpeg"] = stub


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in all tests."""


@pytest.fixture(autouse=True)
def mock_frontend_panel(hass: HomeAssistant) -> Generator[None]:
    """Stub frontend, panel_custom, and zeroconf for headless HA tests."""
    hass.config.components.update({"frontend", "panel_custom", "zeroconf"})
    with (
        patch("homeassistant.components.panel_custom.async_register_panel"),
        patch("homeassistant.components.frontend.async_remove_panel"),
        patch("homeassistant.components.frontend.add_extra_js_url"),
        patch(
            "homeassistant.components.zeroconf.async_get_instance",
            return_value=None,
        ),
    ):
        yield


@pytest.fixture
def mock_hass_components(hass: HomeAssistant) -> HomeAssistant:
    """Return hass with frontend/panel_custom/zeroconf marked loaded."""
    _ = async_setup_component
    hass.config.components.update({"http", "frontend", "panel_custom", "zeroconf"})
    return hass
