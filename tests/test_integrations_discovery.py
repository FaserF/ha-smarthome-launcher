"""Unit tests for sanitized HA integration auto-discovery."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

_MODULE_PATH = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "smarthome_launcher"
    / "integrations_discovery.py"
)
_SPEC = importlib.util.spec_from_file_location("integrations_discovery", _MODULE_PATH)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
discover_installed_integrations = _MOD.discover_installed_integrations


class TestIntegrationsDiscovery(unittest.TestCase):
    def test_empty_instance_returns_empty_map(self) -> None:
        hass = SimpleNamespace(
            config=SimpleNamespace(components=set()),
            states=SimpleNamespace(async_entity_ids=lambda: []),
        )
        self.assertEqual(discover_installed_integrations(hass), {})

    def test_detects_components_and_entity_prefixes(self) -> None:
        hass = SimpleNamespace(
            config=SimpleNamespace(
                components={"finance_hub", "openwrt.sensor", "shielddns", "sun"}
            ),
            states=SimpleNamespace(
                async_entity_ids=lambda: [
                    "sensor.aegisbot_incidents",
                    "sensor.db_infoscreen_main",
                    "light.living_room",
                ]
            ),
        )
        result = discover_installed_integrations(hass)
        self.assertEqual(
            set(result.keys()),
            {"finance_hub", "openwrt", "shielddns", "aegisbot", "db_infoscreen"},
        )
        self.assertEqual(result["finance_hub"]["panel_path"], "finance-hub")
        self.assertEqual(result["openwrt"]["mode"], "ha_bridge")
        self.assertEqual(result["shielddns"]["panel_path"], "shielddns")
        self.assertIsNone(result["db_infoscreen"]["panel_path"])
        # Ensure no private hostnames/tokens leak into discovery output
        for meta in result.values():
            self.assertEqual(
                set(meta.keys()),
                {"available", "panel_path", "entity_prefix", "mode"},
            )


if __name__ == "__main__":
    unittest.main()
