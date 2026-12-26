"""Native TCL TV service registrations for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers import config_validation as cv


def async_register_tcl_services(
    hass: HomeAssistant,
    reg: Callable[..., None],
    base: dict[Any, Any],
    resolve_coordinator: Callable[[HomeAssistant, str | None], Any],
    require_companion: Callable[[Any, str], Any],
) -> None:
    """Register native TCL TV audio, settings, audit, and optimize services."""

    async def _handle_tcl_audio_only(call: ServiceCall) -> ServiceResponse:
        coord = resolve_coordinator(hass, call.data.get("entry_id"))
        comp = require_companion(coord, "tcl_audio_only")
        enabled = call.data.get("enabled")
        res = await comp.async_set_tcl_audio_only(None if enabled is None else bool(enabled))
        await coord.async_request_refresh()
        return res

    async def _handle_tcl_audio_output(call: ServiceCall) -> ServiceResponse:
        coord = resolve_coordinator(hass, call.data.get("entry_id"))
        comp = require_companion(coord, "tcl_audio_output")
        res = await comp.async_set_tcl_audio_output(str(call.data["output"]))
        await coord.async_request_refresh()
        return res

    async def _handle_open_tcl_settings(call: ServiceCall) -> ServiceResponse:
        coord = resolve_coordinator(hass, call.data.get("entry_id"))
        comp = require_companion(coord, "open_tcl_settings")
        return await comp.async_open_tcl_settings(str(call.data.get("section", "main")))

    async def _handle_tcl_audit(call: ServiceCall) -> ServiceResponse:
        coord = resolve_coordinator(hass, call.data.get("entry_id"))
        comp = require_companion(coord, "tcl_audit")
        return await comp.async_get_tcl_audit()

    async def _handle_tcl_optimize(call: ServiceCall) -> ServiceResponse:
        coord = resolve_coordinator(hass, call.data.get("entry_id"))
        comp = require_companion(coord, "tcl_optimize")
        return await comp.async_apply_tcl_optimization(str(call.data.get("id", "all")))

    reg(
        "tcl_audio_only",
        _handle_tcl_audio_only,
        {**base, vol.Optional("enabled"): cv.boolean},
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        "tcl_audio_output",
        _handle_tcl_audio_output,
        {**base, vol.Required("output"): cv.string},
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        "open_tcl_settings",
        _handle_open_tcl_settings,
        {**base, vol.Optional("section", default="main"): cv.string},
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg("tcl_audit", _handle_tcl_audit, base, supports_response=SupportsResponse.OPTIONAL)
    reg(
        "tcl_optimize",
        _handle_tcl_optimize,
        {**base, vol.Optional("id", default="all"): cv.string},
        supports_response=SupportsResponse.OPTIONAL,
    )
