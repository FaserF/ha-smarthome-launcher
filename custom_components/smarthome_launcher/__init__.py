"""The Smart Home Launcher integration (TV/Mobile/Desktop + Media Hub)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiohttp import web
from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .ambient_api import async_register_ambient_http_view
from .ambilight_sync import AmbilightSyncCoordinator
from .auth_manager import async_revoke_device_token
from .const import (
    CONF_ADB_PORT,
    CONF_API_KEY,
    CONF_COMPANION_TOKEN,
    CONF_DEVICE_ID,
    CONF_HOST,
    CONF_PORT,
    CONF_REFRESH_TOKEN_ID,
    CONF_SETUP_MODE,
    CONF_WEBHOOK_ID,
    DATA_COORDINATOR_MAP,
    DATA_MEDIA_HUB_MAP,
    DEFAULT_ADB_PORT,
    DEFAULT_COMPANION_PORT,
    DEFAULT_MEDIA_HUB_PORT,
    DOMAIN,
    PLATFORMS,
    SETUP_MODE_ADB,
    SETUP_MODE_COMPANION,
    SETUP_MODE_MEDIA_HUB,
    SETUP_MODE_MEDIA_HUB_COMPANION,
    SETUP_MODE_REMOTE_V2,
)
from .coordinator import SmartHomeLauncherCoordinator
from .frontend.panel import async_sync_panel
from .ha_sentinel_discovery import async_register_with_ha_sentinel
from .mcp_server import async_setup_mcp_server
from .media_hub_client import MediaHubApiClient
from .media_hub_coordinator import MediaHubCoordinator
from .models import LauncherRuntimeData
from .services import async_register_services
from .transport_adb import AdbTransport
from .transport_androidtv_remote import AndroidTvRemoteTransport
from .transport_companion import CompanionClient
from .transport_hub import TransportHub
from .transport_mqtt import MqttTransport
from .ws_api import async_register_ws_commands

_LOGGER = logging.getLogger(__name__)


def _init_logging(entry: ConfigEntry) -> None:
    """Configure centralized redacted ring-buffer logging via faserf-ha-templates."""
    try:
        from faserf_ha_templates.logging_base import setup_integration_logging

        setup_integration_logging(
            DOMAIN, entry, logger=logging.getLogger(f"custom_components.{DOMAIN}")
        )
    except ImportError:
        _LOGGER.debug(
            "faserf_ha_templates.logging_base unavailable; using standard logger"
        )


async def _async_setup_media_hub_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    mode = str(entry.data.get(CONF_SETUP_MODE, SETUP_MODE_MEDIA_HUB))
    client: MediaHubApiClient | None = None
    if mode == SETUP_MODE_MEDIA_HUB:
        client = MediaHubApiClient(
            host=str(entry.data[CONF_HOST]),
            port=int(entry.data.get(CONF_PORT, DEFAULT_MEDIA_HUB_PORT)),
            session=async_get_clientsession(hass),
            api_key=str(entry.data.get(CONF_API_KEY, "")),
        )

    mh_coord = MediaHubCoordinator(hass, client, entry)
    entry.runtime_data = LauncherRuntimeData(media_hub_coordinator=mh_coord)
    hass.data.setdefault(DATA_MEDIA_HUB_MAP, {})[entry.entry_id] = mh_coord

    if mode == SETUP_MODE_MEDIA_HUB_COMPANION and entry.data.get(CONF_WEBHOOK_ID):
        wid = str(entry.data[CONF_WEBHOOK_ID])

        async def _handle_webhook(
            _hass: HomeAssistant, _wid: str, request: web.Request
        ) -> web.Response:
            payload: dict[str, Any] = await request.json()
            return web.json_response(mh_coord.handle_companion_webhook(payload))

        webhook.async_register(
            hass, DOMAIN, "Media Hub Companion", wid, _handle_webhook
        )
    else:
        mh_coord.start_ws_listener()
        budget = float(entry.options.get("startup_timeout", 3.0))
        try:
            async with asyncio.timeout(budget):
                await mh_coord.async_refresh()
        except TimeoutError:
            _LOGGER.info(
                "Media Hub %s startup refresh exceeded %.1fs; continuing in background",
                entry.entry_id,
                budget,
            )
            entry.async_create_background_task(
                hass,
                mh_coord.async_refresh(),
                name=f"{DOMAIN}_mh_refresh_{entry.entry_id}",
            )

    async_register_ws_commands(hass)
    async_register_ambient_http_view(hass)
    async_register_services(hass)
    async_setup_mcp_server(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_sync_panel(hass)

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    entry.async_create_background_task(
        hass,
        async_register_with_ha_sentinel(hass, entry),
        name=f"{DOMAIN}_ha_sentinel_discovery",
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Smart Home Launcher (device or Media Hub) from a config entry."""
    _init_logging(entry)
    mode = str(entry.data.get(CONF_SETUP_MODE, SETUP_MODE_COMPANION))
    if mode in (SETUP_MODE_MEDIA_HUB, SETUP_MODE_MEDIA_HUB_COMPANION):
        return await _async_setup_media_hub_entry(hass, entry)

    host = str(entry.data[CONF_HOST])
    device_id = str(entry.data.get(CONF_DEVICE_ID, entry.entry_id))
    port = int(entry.data.get(CONF_PORT, DEFAULT_COMPANION_PORT))
    adb_port = int(entry.data.get(CONF_ADB_PORT, DEFAULT_ADB_PORT))

    companion: CompanionClient | None = None
    remote_v2: AndroidTvRemoteTransport | None = None
    adb: AdbTransport | None = None

    if mode == SETUP_MODE_COMPANION:
        session = async_get_clientsession(hass)
        companion = CompanionClient(
            session,
            host,
            port,
            token=entry.data.get(CONF_COMPANION_TOKEN),
        )
        remote_v2 = AndroidTvRemoteTransport(hass, host, device_id=device_id)
        adb = AdbTransport(hass, host, adb_port)
    elif mode == SETUP_MODE_REMOTE_V2:
        remote_v2 = AndroidTvRemoteTransport(hass, host, device_id=device_id)
        adb = AdbTransport(hass, host, adb_port)
    elif mode == SETUP_MODE_ADB:
        adb = AdbTransport(hass, host, adb_port)

    mqtt_transport = MqttTransport(hass, device_id)
    hub = TransportHub(
        mqtt=mqtt_transport,
        companion=companion,
        remote_v2=remote_v2,
        adb=adb,
    )
    coordinator = SmartHomeLauncherCoordinator(hass, entry, hub)
    mqtt_transport._on_event = lambda ev, data: coordinator.handle_push_event(
        {"type": ev, "data": data}
    )
    if companion is not None:
        companion._on_event = coordinator.handle_push_event
    if remote_v2 is not None:
        remote_v2._on_state_change = coordinator.handle_push_event

    ambilight = AmbilightSyncCoordinator(hass, entry)
    entry.runtime_data = LauncherRuntimeData(
        coordinator=coordinator,
        hub=hub,
        ambilight=ambilight,
    )

    coordinators = hass.data.setdefault(DATA_COORDINATOR_MAP, {})
    coordinators[entry.entry_id] = coordinator

    await hub.async_start()
    await coordinator.async_config_entry_first_refresh()

    async_register_ws_commands(hass)
    async_register_ambient_http_view(hass)
    async_register_services(hass)
    async_setup_mcp_server(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_sync_panel(hass)

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    entry.async_create_background_task(
        hass,
        async_register_with_ha_sentinel(hass, entry),
        name=f"{DOMAIN}_ha_sentinel_discovery",
    )
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Smart Home Launcher config entry cleanly."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        runtime: LauncherRuntimeData = entry.runtime_data
        if runtime.media_hub_coordinator is not None:
            await runtime.media_hub_coordinator.stop_ws_listener()
            if entry.data.get(CONF_WEBHOOK_ID):
                webhook.async_unregister(hass, str(entry.data[CONF_WEBHOOK_ID]))
            hass.data.get(DATA_MEDIA_HUB_MAP, {}).pop(entry.entry_id, None)
        if runtime.ambilight is not None:
            await runtime.ambilight.async_restore_lights()
        if runtime.hub is not None:
            await runtime.hub.async_stop()
        hass.data.get(DATA_COORDINATOR_MAP, {}).pop(entry.entry_id, None)
        await async_sync_panel(hass)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Revoke provisioned HA RefreshToken when an entry is deleted."""
    token_id = entry.data.get(CONF_REFRESH_TOKEN_ID)
    if token_id:
        async_revoke_device_token(hass, str(token_id))
