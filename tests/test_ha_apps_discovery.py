"""Tests for universal HA Ingress & integration app discovery."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

_MODULE_PATH = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "smarthome_launcher"
    / "integrations_discovery.py"
)
_SPEC = importlib.util.spec_from_file_location("integrations_discovery", _MODULE_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
discover_ha_apps = _MOD.discover_ha_apps
discover_installed_integrations = _MOD.discover_installed_integrations


def _state(
    entity_id: str, state: str, friendly_name: str = "", unit: str = ""
) -> SimpleNamespace:
    attrs = {"friendly_name": friendly_name}
    if unit:
        attrs["unit_of_measurement"] = unit
    return SimpleNamespace(entity_id=entity_id, state=state, attributes=attrs)


def _panel(
    title: str, component_name: str = "custom", config: dict | None = None
) -> SimpleNamespace:
    return SimpleNamespace(
        sidebar_title=title, component_name=component_name, config=config or {}
    )


def _make_hass(
    components: list[str],
    states: list[SimpleNamespace],
    panels: dict[str, SimpleNamespace],
) -> SimpleNamespace:
    return SimpleNamespace(
        config=SimpleNamespace(components=components),
        states=SimpleNamespace(
            async_all=lambda: states,
            async_entity_ids=lambda: [s.entity_id for s in states],
        ),
        data={"frontend_panels": panels},
    )


def test_discovers_builtin_and_ingress_apps_with_kpis_and_controls() -> None:
    hass = _make_hass(
        components=["finance_hub", "drillisch", "antigravity"],
        states=[
            _state("sensor.finance_hub_balance", "1234.50", "Net Balance", "EUR"),
            _state("sensor.drillisch_remaining_gb", "18.4", "Data Left", "GB"),
            _state("button.drillisch_refresh", "unknown", "Refresh Tariff"),
            _state("switch.antigravity_worker", "on", "Worker Node"),
            _state("sensor.paperless_documents", "42", "Documents"),
        ],
        panels={
            "finance-hub": _panel("Finance Hub", "custom"),
            "my-ingress-tool": _panel("My Ingress Tool", "hassio", {"ingress": True}),
            "lovelace": _panel("Overview", "lovelace"),
        },
    )

    apps = {a["id"]: a for a in discover_ha_apps(hass)}
    assert "finance_hub" in apps
    assert apps["finance_hub"]["source"] == "ha_panel"
    assert apps["finance_hub"]["kpis"][0]["state"] == "1234.50"

    assert "drillisch" in apps
    assert apps["drillisch"]["source"] == "ha_native_only"
    assert apps["drillisch"]["kpis"][0]["unit"] == "GB"
    assert apps["drillisch"]["controls"][0]["service"] == "press"

    assert "antigravity" in apps
    assert apps["antigravity"]["source"] == "ha_ingress"
    assert apps["antigravity"]["controls"][0]["service"] == "toggle"

    assert "paperless_ngx" in apps
    assert "my_ingress_tool" in apps
    assert apps["my_ingress_tool"]["source"] == "ha_ingress"
    assert "lovelace" not in apps


def test_discovery_contains_no_private_hostnames_or_tokens() -> None:
    hass = _make_hass(
        components=["komodo", "omniroute", "wikijs"],
        states=[_state("sensor.komodo_stacks", "7", "Active Stacks")],
        panels={},
    )
    apps = discover_ha_apps(hass)
    serialized = str(apps).lower()
    assert "fabiseitz.de" not in serialized
    assert "tailnet" not in serialized
    assert "100.64." not in serialized
    assert "token" not in serialized
    legacy = discover_installed_integrations(hass)
    assert legacy["komodo"]["available"] is True
    assert legacy["omniroute"]["available"] is True
    assert legacy["wikijs"]["available"] is True
