"""The Smart Home Launcher integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .ambilight_sync import AmbilightSyncCoordinator
from .auth_manager import async_revoke_device_token
from .const import (
    CONF_ADB_PORT,
    CONF_COMPANION_TOKEN,
    CONF_DEVICE_ID,
    CONF_HOST,
    CONF_PORT,
    CONF_REFRESH_TOKEN_ID,
    CONF_SETUP_MODE,
    DATA_COORDINATOR_MAP,
    DEFAULT_ADB_PORT,
    DEFAULT_COMPANION_PORT,
    DOMAIN,
    PLATFORMS,
    SETUP_MODE_ADB,
    SETUP_MODE_COMPANION,
    SETUP_MODE_REMOTE_V2,
)
from .coordinator import SmartHomeLauncherCoordinator
from .frontend.panel import async_sync_panel
from .ha_sentinel_discovery import async_register_with_ha_sentinel
from .models import LauncherRuntimeData
from .services import async_register_services
from .transport_adb import AdbTransport
from .transport_androidtv_remote import AndroidTvRemoteTransport
from .transport_companion import CompanionClient
from .transport_hub import TransportHub
from .ws_api import async_register_ws_commands

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Smart Home Launcher from a config entry."""
    host = str(entry.data[CONF_HOST])
    device_id = str(entry.data.get(CONF_DEVICE_ID, entry.entry_id))
    mode = str(entry.data.get(CONF_SETUP_MODE, SETUP_MODE_COMPANION))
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

    hub = TransportHub(companion=companion, remote_v2=remote_v2, adb=adb)
    coordinator = SmartHomeLauncherCoordinator(hass, entry, hub)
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
    async_register_services(hass)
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
        await runtime.ambilight.async_restore_lights()
        await runtime.hub.async_stop()
        coordinators = hass.data.get(DATA_COORDINATOR_MAP, {})
        coordinators.pop(entry.entry_id, None)
        await async_sync_panel(hass)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Revoke provisioned HA RefreshToken when an entry is deleted."""
    token_id = entry.data.get(CONF_REFRESH_TOKEN_ID)
    if token_id:
        async_revoke_device_token(hass, str(token_id))
