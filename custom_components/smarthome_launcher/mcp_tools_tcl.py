"""Native TCL TV MCP tool registrations for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def register_tcl_mcp_tools(
    core: Any,
    hass: HomeAssistant,
    resolve_entry_id: Callable[[HomeAssistant, str | None], str | None],
    obj_schema: Callable[..., dict[str, Any]],
) -> None:
    """Register native TCL TV MCP tools onto McpServerCore."""

    @core.tool(
        "launcher_tcl_audio_only",
        "Enable, disable, or toggle native TCL Audio Only mode (screen off, audio continues).",
        obj_schema({"device": {"type": "string"}, "enabled": {"type": "boolean"}}),
        read_only=False,
        category="tcl_tv",
    )
    async def _tcl_ao(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if "enabled" in args and args["enabled"] is not None:
            payload["enabled"] = bool(args["enabled"])
        eid = resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, "tcl_audio_only", payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}

    @core.tool(
        "launcher_tcl_audio_output",
        "Switch native TCL TV audio output (auto, speaker, bluetooth, speaker_and_bluetooth, headphone, speaker_and_headphone, hdmi_arc, spdif).",
        obj_schema({"device": {"type": "string"}, "output": {"type": "string"}}, ("output",)),
        read_only=False,
        category="tcl_tv",
    )
    async def _tcl_out(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"output": str(args["output"])}
        eid = resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, "tcl_audio_output", payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}

    @core.tool(
        "launcher_open_tcl_settings",
        "Open native TCL TV settings (main, quick, picture, sound, audio_output, live_tv, bt_pair).",
        obj_schema({"device": {"type": "string"}, "section": {"type": "string"}}),
        read_only=False,
        category="tcl_tv",
    )
    async def _tcl_settings(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"section": str(args.get("section") or "main")}
        eid = resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, "open_tcl_settings", payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}

    @core.tool(
        "launcher_tcl_audit",
        "Run universal TCL TV settings optimization audit and return current vs recommended values.",
        obj_schema({"device": {"type": "string"}}),
        read_only=True,
        category="tcl_tv",
    )
    async def _tcl_audit(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        eid = resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, "tcl_audit", payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}

    @core.tool(
        "launcher_tcl_optimize",
        "Apply one recommended TCL TV optimization by id or 'all' safe optimizations.",
        obj_schema({"device": {"type": "string"}, "id": {"type": "string"}}),
        read_only=False,
        category="tcl_tv",
    )
    async def _tcl_opt(args: dict[str, Any]) -> dict[str, Any]:
        payload: dict[str, Any] = {"id": str(args.get("id") or "all")}
        eid = resolve_entry_id(hass, args.get("device"))
        if eid:
            payload["entry_id"] = eid
        resp = await hass.services.async_call(
            DOMAIN, "tcl_optimize", payload, blocking=True, return_response=True
        )
        return {"ok": True, "entry_id": eid, "response": resp}
