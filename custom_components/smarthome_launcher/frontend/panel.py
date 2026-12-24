"""Sidebar panel and Lovelace card bundle registration."""

from __future__ import annotations

import hashlib
import inspect
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig

from ..const import (
    CONF_PANEL_ENABLED,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    DATA_COORDINATOR_MAP,
    DATA_DASHBOARD_REGISTERED,
    DATA_PANEL_REGISTERED,
    DATA_STATIC_REGISTERED,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_PANEL_ICON,
    DEFAULT_PANEL_TITLE,
    DOMAIN,
    PANEL_URL_PATH,
    STATIC_URL_PATH,
)

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

STATIC_DIR: Final = Path(__file__).resolve().parent.parent / "static"
PANEL_ENTRY: Final = "smarthome-launcher-panel.js"
DASHBOARD_ENTRY: Final = "smarthome-launcher-cards.js"


def _file_cache_key(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


async def async_sync_panel(hass: HomeAssistant) -> None:
    """Register or remove static assets, dashboard cards, and sidebar panel."""
    if getattr(hass, "http", None) is None:
        return

    if not hass.data.get(DATA_STATIC_REGISTERED) and STATIC_DIR.is_dir():
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL_PATH, str(STATIC_DIR), cache_headers=True)]
        )
        hass.data[DATA_STATIC_REGISTERED] = True

    dash_path = STATIC_DIR / "dashboard" / DASHBOARD_ENTRY
    if not hass.data.get(DATA_DASHBOARD_REGISTERED):
        dash_key = await hass.async_add_executor_job(_file_cache_key, dash_path)
        if dash_key is not None and hasattr(frontend, "add_extra_js_url"):
            frontend.add_extra_js_url(
                hass, f"{STATIC_URL_PATH}/dashboard/{DASHBOARD_ENTRY}?v={dash_key}"
            )
            hass.data[DATA_DASHBOARD_REGISTERED] = True

    coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
    active_opts = None
    for coord in coordinators.values():
        if bool(
            coord.config_entry.options.get(CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED)
        ):
            active_opts = coord.config_entry.options
            break
    if active_opts is None:
        from ..const import DATA_MEDIA_HUB_MAP

        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            if bool(
                mh_coord.config_entry.options.get(
                    CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED
                )
            ):
                active_opts = mh_coord.config_entry.options
                break

    panel_path = STATIC_DIR / "panel" / PANEL_ENTRY
    cache_key = await hass.async_add_executor_job(_file_cache_key, panel_path)
    if cache_key is None:
        return

    if active_opts is None:
        if hass.data.get(DATA_PANEL_REGISTERED):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
            hass.data.pop(DATA_PANEL_REGISTERED, None)
        return

    title = (
        str(active_opts.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE)).strip()
        or DEFAULT_PANEL_TITLE
    )
    icon = (
        str(active_opts.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON)).strip()
        or DEFAULT_PANEL_ICON
    )
    kwargs: dict[str, Any] = {
        "webcomponent_name": "smarthome-launcher-panel",
        "frontend_url_path": PANEL_URL_PATH,
        "sidebar_title": title,
        "sidebar_icon": icon,
        "module_url": f"{STATIC_URL_PATH}/panel/{PANEL_ENTRY}?v={cache_key}",
        "embed_iframe": False,
        "require_admin": True,
        "config_panel_domain": DOMAIN,
        "handle_safe_area": True,
    }
    try:
        sig = inspect.signature(panel_custom.async_register_panel)
        if not any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
    except (TypeError, ValueError) as err:
        _LOGGER.debug("Could not inspect async_register_panel signature: %s", err)

    if hass.data.get(DATA_PANEL_REGISTERED):
        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    await panel_custom.async_register_panel(hass, **kwargs)
    hass.data[DATA_PANEL_REGISTERED] = True
