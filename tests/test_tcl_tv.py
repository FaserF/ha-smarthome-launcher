"""Unit tests for native TCL TV entities, coordinator merge, and MCP tools."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.smarthome_launcher.models import LauncherState
from custom_components.smarthome_launcher.select import TclAudioOutputSelectEntity
from custom_components.smarthome_launcher.switch import TclAudioOnlySwitchEntity


def _make_coord() -> SimpleNamespace:
    state = LauncherState(
        online=True,
        device_id="living_tv",
        device_name="Living Room TV",
        tcl_tv_supported=True,
        capabilities=["tcl_tv"],
    )
    companion = SimpleNamespace(
        async_set_tcl_audio_only=AsyncMock(return_value={"ok": True, "audio_only": True, "audio_only_mode": "blackout_overlay"}),
        async_set_tcl_audio_output=AsyncMock(return_value={"ok": True, "audio_output": "hdmi_arc"}),
        async_open_tcl_settings=AsyncMock(return_value={"ok": True, "section": "main"}),
    )
    coord = SimpleNamespace(
        data=state,
        hub=SimpleNamespace(companion=companion),
        config_entry=SimpleNamespace(entry_id="eid-tcl", data={"device_id": "living_tv"}),
        async_set_updated_data=MagicMock(),
    )
    return coord


@pytest.mark.asyncio
async def test_tcl_audio_only_switch() -> None:
    coord = _make_coord()
    sw = TclAudioOnlySwitchEntity(coord)
    assert sw.is_on is False
    await sw.async_turn_on()
    assert sw.is_on is True
    assert sw.extra_state_attributes["audio_only_mode"] == "blackout_overlay"
    coord.hub.companion.async_set_tcl_audio_only.assert_awaited_with(True)

    coord.hub.companion.async_set_tcl_audio_only.return_value = {"ok": True, "audio_only": False, "audio_only_mode": "none"}
    await sw.async_turn_off()
    assert sw.is_on is False


@pytest.mark.asyncio
async def test_tcl_audio_output_select() -> None:
    coord = _make_coord()
    sel = TclAudioOutputSelectEntity(coord)
    assert "hdmi_arc" in sel.options
    assert "speaker_and_headphone" in sel.options
    await sel.async_select_option("hdmi_arc")
    assert sel.current_option == "hdmi_arc"
    coord.hub.companion.async_set_tcl_audio_output.assert_awaited_with("hdmi_arc")
