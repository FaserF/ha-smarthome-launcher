"""Authenticated REST endpoint exposing discovered HA Ingress & integration apps."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .integrations_discovery import discover_ha_apps

DATA_HA_APPS_VIEW_REGISTERED = f"{DOMAIN}_ha_apps_view_registered"


class HaAppsCatalogView(HomeAssistantView):
    """Authenticated REST endpoint GET /api/smarthome_launcher/apps."""

    url = f"/api/{DOMAIN}/apps"
    name = f"api:{DOMAIN}:apps"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        return self.json({"apps": discover_ha_apps(hass)})


def async_register_ha_apps_http_view(hass: HomeAssistant) -> None:
    """Idempotently register the HA Apps catalog REST HTTP view."""
    if getattr(hass, "http", None) is None or hass.data.get(
        DATA_HA_APPS_VIEW_REGISTERED
    ):
        return
    hass.http.register_view(HaAppsCatalogView())
    hass.data[DATA_HA_APPS_VIEW_REGISTERED] = True
