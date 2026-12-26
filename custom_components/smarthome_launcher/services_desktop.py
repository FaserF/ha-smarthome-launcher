"""Windows Desktop Companion v2 service registration helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv


def async_register_desktop_services(
    hass: HomeAssistant,
    reg: Callable[..., None],
    base: dict[Any, Any],
    resolve_coordinator: Callable[[HomeAssistant, str | None], Any],
    require_companion: Callable[[Any, str], Any],
) -> None:
    """Register Windows Desktop Companion v2 services."""

    async def _handle_run_powershell(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "run_powershell")
        return await comp.run_shell(
            str(call.data["command"]),
            shell="powershell",
            timeout_seconds=int(call.data.get("timeout_seconds", 30)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_run_shell(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "run_shell")
        return await comp.run_shell(
            str(call.data["command"]),
            shell=str(call.data.get("shell", "shell")),
            timeout_seconds=int(call.data.get("timeout_seconds", 30)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_window_action(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "window_action")
        action = str(call.data["action"]).lower()
        if action == "list":
            return {"windows": await comp.list_windows()}
        return await comp.window_action(
            action,
            target=call.data.get("target"),
            x=call.data.get("x"),
            y=call.data.get("y"),
            width=call.data.get("width"),
            height=call.data.get("height"),
        )

    async def _handle_process_action(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "process_action")
        action = str(call.data["action"]).lower()
        if action == "list":
            return {"processes": await comp.list_processes()}
        if call.data.get("pid") is None:
            raise vol.Invalid("'pid' is required when action is 'kill'")
        return await comp.kill_process(
            int(call.data["pid"]),
            force=bool(call.data.get("force", False)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_file_list(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "file_list")
        return await comp.file_list(str(call.data["path"]))

    async def _handle_file_read(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "file_read")
        return await comp.file_read(str(call.data["path"]))

    async def _handle_file_write(call: ServiceCall) -> ServiceResponse:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "file_write")
        return await comp.file_write(
            str(call.data["path"]),
            str(call.data["content"]),
            overwrite=bool(call.data.get("overwrite", True)),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_send_input(call: ServiceCall) -> None:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "send_input")
        await comp.send_remote_input(
            str(call.data["action"]),
            dict(call.data.get("params") or {}),
            telegram_approved=bool(call.data.get("telegram_approved", False)),
        )

    async def _handle_set_clipboard(call: ServiceCall) -> None:
        comp = require_companion(resolve_coordinator(hass, call.data.get("entry_id")), "set_clipboard")
        await comp.set_clipboard(str(call.data["text"]))

    shell_schema = {
        **base,
        vol.Required("command"): cv.string,
        vol.Optional("timeout_seconds", default=30): vol.All(int, vol.Range(min=1, max=600)),
        vol.Optional("telegram_approved", default=False): cv.boolean,
    }
    reg("run_powershell", _handle_run_powershell, shell_schema, supports_response=SupportsResponse.OPTIONAL)
    reg(
        "run_shell",
        _handle_run_shell,
        {**shell_schema, vol.Optional("shell", default="shell"): cv.string},
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        "window_action",
        _handle_window_action,
        {
            **base,
            vol.Required("action"): cv.string,
            vol.Optional("target"): cv.string,
            vol.Optional("x"): int,
            vol.Optional("y"): int,
            vol.Optional("width"): int,
            vol.Optional("height"): int,
        },
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        "process_action",
        _handle_process_action,
        {
            **base,
            vol.Required("action"): cv.string,
            vol.Optional("pid"): int,
            vol.Optional("force", default=False): cv.boolean,
            vol.Optional("telegram_approved", default=False): cv.boolean,
        },
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg("file_list", _handle_file_list, {**base, vol.Required("path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    reg("file_read", _handle_file_read, {**base, vol.Required("path"): cv.string}, supports_response=SupportsResponse.OPTIONAL)
    reg(
        "file_write",
        _handle_file_write,
        {
            **base,
            vol.Required("path"): cv.string,
            vol.Required("content"): cv.string,
            vol.Optional("overwrite", default=True): cv.boolean,
            vol.Optional("telegram_approved", default=False): cv.boolean,
        },
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        "send_input",
        _handle_send_input,
        {
            **base,
            vol.Required("action"): cv.string,
            vol.Optional("params"): dict,
            vol.Optional("telegram_approved", default=False): cv.boolean,
        },
    )
    reg("set_clipboard", _handle_set_clipboard, {**base, vol.Required("text"): cv.string})
