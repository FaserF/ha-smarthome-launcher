"""Core tests for ha-smarthome-launcher."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.ambilight_sync import AmbilightSyncCoordinator
from custom_components.smarthome_launcher.auth_manager import (
    async_mint_device_refresh_token,
    async_revoke_device_token,
    verify_device_secret,
)
from custom_components.smarthome_launcher.briefing import build_briefing_context
from custom_components.smarthome_launcher.const import (
    CONF_ALLOW_PRIVILEGED_ACTIONS,
    CONF_AMBILIGHT_ENABLED,
    CONF_AMBILIGHT_LIGHTS,
    CONF_BRIEFING_ENERGY_ENTITY,
    CONF_BRIEFING_WEATHER_ENTITY,
    CONF_COMPANION_TOKEN,
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_DEVICE_SECRET,
    CONF_HOST,
    CONF_PORT,
    CONF_REFRESH_TOKEN_ID,
    CONF_SETUP_MODE,
    DOMAIN,
    EVENT_WALLPAPER_SYNC,
    SETUP_MODE_COMPANION,
    TRANSPORT_ADB,
    TRANSPORT_COMPANION,
    TRANSPORT_REMOTE_V2,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.smarthome_launcher.exceptions import PrivilegedActionDisabled
from custom_components.smarthome_launcher.models import UpdateStoreItem
from custom_components.smarthome_launcher.transport_hub import TransportHub

COMP_DIR = (
    Path(__file__).resolve().parent.parent / "custom_components" / "smarthome_launcher"
)


def test_update_store_excludes_ha_fleet_loops() -> None:
    """Mirrored ha_fleet updates must never create HA update entities."""
    assert (
        UpdateStoreItem.from_dict({"id": "ha_fleet:update.core", "source": "ha_fleet"})
        is None
    )
    assert UpdateStoreItem.from_dict({"id": "core", "source": "home_assistant"}) is None
    assert UpdateStoreItem.from_dict({"id": "uninstalled", "installed": False}) is None
    item = UpdateStoreItem.from_dict(
        {
            "id": "smarttube",
            "name": "SmartTube",
            "source": "github",
            "installed_version": "1.0.0",
            "latest_version": "1.1.0",
        }
    )
    assert item is not None
    assert item.update_available is True


def test_verify_device_secret_constant_time() -> None:
    """Secret verification must match case-insensitively and reject blanks."""
    secret = "a" * 64
    assert verify_device_secret(secret, secret.upper()) is True
    assert verify_device_secret(secret, "b" * 64) is False
    assert verify_device_secret(secret, "") is False


async def test_refresh_token_mint_and_revoke(hass: HomeAssistant) -> None:
    """Zero-copy auth mints a RefreshToken and revokes it cleanly."""
    user = await hass.auth.async_create_user("Launcher User")
    token_id, jwt_tok = await async_mint_device_refresh_token(
        hass, user, "dev-01", "Living Room TV"
    )
    assert token_id
    assert jwt_tok
    assert async_revoke_device_token(hass, token_id) is True
    assert async_revoke_device_token(hass, token_id) is False


async def test_hybrid_transport_priority_and_fallback() -> None:
    """TransportHub routes Companion -> Remote v2 -> ADB."""
    companion = MagicMock()
    companion.token = "tok"
    companion.connected = False
    companion.async_send_key = AsyncMock(side_effect=Exception("unused"))

    remote_v2 = MagicMock()
    remote_v2.connected = True
    remote_v2.async_send_key = AsyncMock()

    adb = MagicMock()
    adb.connected = True
    adb.async_send_key = AsyncMock()

    hub = TransportHub(companion=None, remote_v2=remote_v2, adb=adb)
    assert hub.active_transport == TRANSPORT_REMOTE_V2
    used = await hub.async_send_key("HOME")
    assert used == TRANSPORT_REMOTE_V2
    remote_v2.async_send_key.assert_awaited_once_with("HOME")

    remote_v2.connected = False
    assert hub.active_transport == TRANSPORT_ADB
    used2 = await hub.async_send_key("DPAD_UP")
    assert used2 == TRANSPORT_ADB
    adb.async_send_key.assert_awaited_once_with("19")

    companion.connected = True
    hub_full = TransportHub(companion=companion, remote_v2=remote_v2, adb=adb)
    assert hub_full.active_transport == TRANSPORT_COMPANION


async def test_setup_unload_and_privileged_gate(hass: HomeAssistant) -> None:
    """Setup creates entities, diagnostics redact secrets, and adb_command is gated."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Test TV",
        unique_id="tv-test-1",
        data={
            CONF_SETUP_MODE: SETUP_MODE_COMPANION,
            CONF_HOST: "192.0.2.10",
            CONF_PORT: 8765,
            CONF_DEVICE_ID: "tv-test-1",
            CONF_DEVICE_NAME: "Test TV",
            CONF_COMPANION_TOKEN: "secret-companion-token",
            CONF_DEVICE_SECRET: "d" * 64,
            CONF_REFRESH_TOKEN_ID: "rt-123",
        },
        options={CONF_ALLOW_PRIVILEGED_ACTIONS: False},
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_start_ws",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_stop_ws",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_get_info",
            new_callable=AsyncMock,
            return_value={"device_class": "android_tv", "launcher_version": "8.6.0"},
        ),
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_get_vitals",
            new_callable=AsyncMock,
            return_value={"cpu_percent": 12.5, "ram_percent": 40.0, "screen_on": True},
        ),
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_get_apps",
            new_callable=AsyncMock,
            return_value=[{"package": "org.example.app", "label": "Example"}],
        ),
        patch(
            "custom_components.smarthome_launcher.transport_companion.CompanionClient.async_get_updates",
            new_callable=AsyncMock,
            return_value=[
                {
                    "id": "smarttube",
                    "name": "SmartTube",
                    "source": "github",
                    "installed_version": "1.0",
                    "latest_version": "2.0",
                },
                {"id": "ha_fleet:update.test", "source": "ha_fleet"},
            ],
        ),
        patch(
            "custom_components.smarthome_launcher.transport_androidtv_remote.AndroidTvRemoteTransport.async_connect",
            new_callable=AsyncMock,
            return_value=False,
        ),
        patch(
            "custom_components.smarthome_launcher.transport_adb.AdbTransport.async_connect",
            new_callable=AsyncMock,
            return_value=False,
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert hass.states.get("update.test_tv_smarttube_update") is not None
        assert hass.states.get("update.test_tv_ha_fleet_update_test") is None

        with pytest.raises(PrivilegedActionDisabled):
            await hass.services.async_call(
                DOMAIN,
                "adb_command",
                {"entry_id": entry.entry_id, "command": "echo hi"},
                blocking=True,
            )

        diag = await async_get_config_entry_diagnostics(hass, entry)
        assert diag["entry"]["data"][CONF_COMPANION_TOKEN] == "**REDACTED**"
        assert diag["entry"]["data"][CONF_DEVICE_SECRET] == "**REDACTED**"

        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_config_flow_companion_pairing(hass: HomeAssistant) -> None:
    """Companion config flow pairs device, mints token, and creates entry."""
    await hass.auth.async_create_user("Admin", group_ids=["system-admin"])
    with (
        patch(
            "custom_components.smarthome_launcher.config_flow.CompanionClient.async_get_info",
            new_callable=AsyncMock,
            return_value={
                "device_id": "tv-flow-1",
                "device_name": "Demo TV",
                "device_class": "android_tv",
            },
        ),
        patch(
            "custom_components.smarthome_launcher.config_flow.CompanionClient.async_pair",
            new_callable=AsyncMock,
            return_value="pair-tok-1",
        ),
        patch(
            "custom_components.smarthome_launcher.config_flow.CompanionClient.async_provision_ha",
            new_callable=AsyncMock,
            return_value={"ok": True},
        ),
        patch(
            "custom_components.smarthome_launcher.async_setup_entry", return_value=True
        ),
    ):
        res = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        assert res["type"] == FlowResultType.MENU
        res2 = await hass.config_entries.flow.async_configure(
            res["flow_id"], {"next_step_id": "companion"}
        )
        assert res2["type"] == FlowResultType.FORM
        res3 = await hass.config_entries.flow.async_configure(
            res2["flow_id"],
            {CONF_HOST: "192.0.2.20", CONF_PORT: 8765, "pin": "123456"},
        )
        assert res3["type"] == FlowResultType.CREATE_ENTRY
        assert res3["title"] == "Demo TV"
        assert res3["data"][CONF_COMPANION_TOKEN] == "pair-tok-1"


async def test_ambilight_sync_and_briefing(hass: HomeAssistant) -> None:
    """Ambilight sync fires events & updates lights; briefing uses only configured entities."""
    events: list[Any] = []
    hass.bus.async_listen(EVENT_WALLPAPER_SYNC, lambda e: events.append(e.data))
    hass.states.async_set(
        "light.demo", "on", {"rgb_color": (10, 20, 30), "brightness": 180}
    )
    hass.states.async_set(
        "weather.demo", "sunny", {"temperature": 21, "friendly_name": "Home Weather"}
    )
    hass.states.async_set(
        "sensor.demo_power",
        "450",
        {"unit_of_measurement": "W", "friendly_name": "Grid"},
    )

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.0.2.10"},
        options={
            CONF_AMBILIGHT_ENABLED: True,
            CONF_AMBILIGHT_LIGHTS: ["light.demo"],
            CONF_BRIEFING_WEATHER_ENTITY: "weather.demo",
            CONF_BRIEFING_ENERGY_ENTITY: "sensor.demo_power",
        },
    )
    entry.add_to_hass(hass)

    light_calls: list[dict[str, Any]] = []

    async def _fake_light(call: Any) -> None:
        light_calls.append(dict(call.data))

    hass.services.async_register("light", "turn_on", _fake_light)
    hass.services.async_register("light", "turn_off", _fake_light)

    amb = AmbilightSyncCoordinator(hass, entry)
    res = await amb.async_handle_palette(
        {"active": True, "rgb": [255, 100, 0], "wallpaper_id": "wp1"}
    )
    await hass.async_block_till_done()
    assert res["mode"] == "applied"
    assert len(events) == 1
    assert light_calls[0]["rgb_color"] == [255, 100, 0]

    await amb.async_restore_lights()
    await hass.async_block_till_done()
    assert amb.active is False

    briefing = build_briefing_context(hass, dict(entry.options))
    assert briefing["weather"]["state"] == "sunny"
    assert briefing["energy"]["state"] == "450"


def test_translations_parity() -> None:
    """English and German translations must share identical top-level sections and keys."""
    en = json.loads((COMP_DIR / "translations" / "en.json").read_text(encoding="utf-8"))
    de = json.loads((COMP_DIR / "translations" / "de.json").read_text(encoding="utf-8"))
    assert set(en.keys()) == set(de.keys())
    for section in ("config", "options", "exceptions", "issues", "entity"):
        assert set(en[section].keys()) == set(de[section].keys())


def test_coordinator_module_importable(hass: HomeAssistant) -> None:
    """Smoke check coordinator instantiates cleanly."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HOST: "192.0.2.30"})
    entry.add_to_hass(hass)
    hub = TransportHub()
    coord = SmartHomeLauncherCoordinator(hass, entry, hub)
    assert coord.data.device_id == entry.entry_id
