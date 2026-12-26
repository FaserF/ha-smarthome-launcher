"""Media Hub and update-all service registration helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    DATA_COORDINATOR_MAP,
    DATA_MEDIA_HUB_MAP,
    SERVICE_CREATE_TOGETHER_SESSION,
    SERVICE_INSTALL_EXTENSION,
    SERVICE_JOIN_TOGETHER_SESSION,
    SERVICE_PLAY_DEEP_LINK,
    SERVICE_PLAY_URI,
    SERVICE_TRANSFER_PLAYLIST,
)


def async_register_media_services(
    hass: HomeAssistant,
    reg: Callable[..., None],
    base: dict[Any, Any],
) -> None:
    """Register Media Hub playback/extension and device update-all services."""

    def _mh_clients() -> list[Any]:
        return [
            c.client
            for c in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values()
            if getattr(c, "client", None) is not None
        ]

    async def _refresh_mh() -> None:
        for mh_coord in hass.data.get(DATA_MEDIA_HUB_MAP, {}).values():
            await mh_coord.async_request_refresh()

    async def _handle_play_uri(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.send_command("play", uri=str(call.data["uri"]))

    async def _handle_install_extension(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.install_extension(ext_id=call.data.get("extension_id"), url=call.data.get("url"))

    async def _handle_create_together(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.create_together_room(str(call.data.get("name") or "Listening Room"))

    async def _handle_join_together(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.join_together_room(str(call.data["room_id"]))

    async def _handle_transfer_playlist(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.export_m3u(
                str(call.data.get("name") or "Exported Playlist"),
                list(call.data.get("tracks") or []),
            )

    async def _handle_check_ext_updates(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.check_extension_updates()
        await _refresh_mh()

    async def _handle_update_all_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.update_all_extensions()
        await _refresh_mh()

    async def _handle_approve_ext_update(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.approve_extension_update(str(call.data["extension_id"]))
        await _refresh_mh()

    async def _handle_toggle_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.toggle_extension(str(call.data["extension_id"]), bool(call.data["enabled"]))
        await _refresh_mh()

    async def _handle_uninstall_ext(call: ServiceCall) -> None:
        for cli in _mh_clients():
            await cli.uninstall_extension(str(call.data["extension_id"]))
        await _refresh_mh()

    async def _handle_update_all_device(call: ServiceCall) -> None:
        target = call.data.get("entry_id")
        coords = hass.data.get(DATA_COORDINATOR_MAP, {})
        targets = [coords[target]] if target and target in coords else list(coords.values())
        for coord in targets:
            comp = coord.config_entry.runtime_data.hub.companion
            if comp is not None:
                await comp.async_update_all()
                await coord.async_request_refresh()

    reg(SERVICE_PLAY_URI, _handle_play_uri, {vol.Required("uri"): cv.string})
    reg(SERVICE_PLAY_DEEP_LINK, _handle_play_uri, {vol.Required("uri"): cv.string})
    reg(
        SERVICE_INSTALL_EXTENSION,
        _handle_install_extension,
        {vol.Optional("extension_id"): cv.string, vol.Optional("url"): cv.string},
    )
    reg(
        SERVICE_CREATE_TOGETHER_SESSION,
        _handle_create_together,
        {vol.Optional("name", default="Listening Room"): cv.string},
    )
    reg(SERVICE_JOIN_TOGETHER_SESSION, _handle_join_together, {vol.Required("room_id"): cv.string})
    reg(
        SERVICE_TRANSFER_PLAYLIST,
        _handle_transfer_playlist,
        {vol.Optional("name", default="Exported Playlist"): cv.string, vol.Optional("tracks"): list},
    )
    reg("check_extension_updates", _handle_check_ext_updates, {})
    reg("update_all_extensions", _handle_update_all_ext, {})
    reg("approve_extension_update", _handle_approve_ext_update, {vol.Required("extension_id"): cv.string})
    reg(
        "toggle_extension",
        _handle_toggle_ext,
        {vol.Required("extension_id"): cv.string, vol.Required("enabled"): cv.boolean},
    )
    reg("uninstall_extension", _handle_uninstall_ext, {vol.Required("extension_id"): cv.string})
    reg("update_all_device_updates", _handle_update_all_device, base)
