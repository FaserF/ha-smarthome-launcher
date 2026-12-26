"""Telemetry and state Sensor entities for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfDataRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEVICE_CLASS_WINDOWS_DESKTOP
from .coordinator import SmartHomeLauncherCoordinator
from .entity import SmartHomeLauncherEntity
from .models import LauncherState

_WINDOWS_CAPS = frozenset({"remote_agent", "mcp", "windows_remote", "remote_v2"})


def _has_windows_remote(coordinator: Any) -> bool:
    entry = getattr(coordinator, "config_entry", None)
    data = getattr(coordinator, "data", None)
    dclass = str(
        getattr(data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    caps = {str(c).lower() for c in (getattr(data, "capabilities", None) or ())}
    return dclass == DEVICE_CLASS_WINDOWS_DESKTOP or bool(caps & _WINDOWS_CAPS)


def _read_attr(state: Any, key: str, default: Any = None) -> Any:
    val = getattr(state, key, None)
    if val is not None:
        return val
    vitals = getattr(state, "vitals", None)
    if vitals is not None:
        val = getattr(vitals, key, None)
        if val is not None:
            return val
    extra = getattr(state, "os_vitals", None)
    if isinstance(extra, dict) and key in extra:
        return extra[key]
    return default


@dataclass(frozen=True, kw_only=True)
class LauncherSensorDescription(SensorEntityDescription):
    """Describes a Smart Home Launcher sensor."""

    value_fn: Callable[[LauncherState], Any]


SENSOR_DESCRIPTIONS: tuple[LauncherSensorDescription, ...] = (
    LauncherSensorDescription(
        key="foreground_app",
        translation_key="foreground_app",
        value_fn=lambda d: d.foreground_app_name or d.foreground_app,
    ),
    LauncherSensorDescription(
        key="active_profile",
        translation_key="active_profile",
        value_fn=lambda d: next(
            (p.name for p in d.profiles if p.profile_id == d.active_profile_id),
            d.active_profile_id,
        ),
    ),
    LauncherSensorDescription(
        key="active_transport",
        translation_key="active_transport",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.active_transport,
    ),
    LauncherSensorDescription(
        key="device_class",
        translation_key="device_class",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.device_class,
    ),
    LauncherSensorDescription(
        key="cpu_percent",
        translation_key="cpu_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.cpu_percent,
    ),
    LauncherSensorDescription(
        key="ram_percent",
        translation_key="ram_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.ram_percent,
    ),
    LauncherSensorDescription(
        key="storage_free_percent",
        translation_key="storage_free_percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.storage_free_percent,
    ),
    LauncherSensorDescription(
        key="net_rx_kbps",
        translation_key="net_rx_kbps",
        native_unit_of_measurement=UnitOfDataRate.KILOBITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.vitals.net_rx_kbps,
    ),
    LauncherSensorDescription(
        key="net_tx_kbps",
        translation_key="net_tx_kbps",
        native_unit_of_measurement=UnitOfDataRate.KILOBITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.vitals.net_tx_kbps,
    ),
    LauncherSensorDescription(
        key="pending_updates",
        translation_key="pending_updates",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: sum(1 for u in d.updates.values() if u.update_available),
    ),
    LauncherSensorDescription(
        key="error_count",
        translation_key="error_count",
        state_class=SensorStateClass.TOTAL,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.error_count,
    ),
)

WINDOWS_SENSOR_DESCRIPTIONS: tuple[LauncherSensorDescription, ...] = (
    LauncherSensorDescription(
        key="battery_percent",
        translation_key="battery_percent",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _read_attr(d, "battery_percent"),
    ),
    LauncherSensorDescription(
        key="active_window_title",
        translation_key="active_window_title",
        value_fn=lambda d: _read_attr(d, "active_window_title")
        or d.foreground_app_name
        or d.foreground_app,
    ),
    LauncherSensorDescription(
        key="remote_tier2_mode",
        translation_key="remote_tier2_mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _read_attr(d, "remote_tier2_mode", "TELEGRAM_APPROVAL"),
    ),
    LauncherSensorDescription(
        key="mcp_url",
        translation_key="mcp_url",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _read_attr(d, "mcp_url"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import MEDIA_HUB_SENSORS, MediaHubSensorEntity

        async_add_entities(
            [
                MediaHubSensorEntity(runtime.media_hub_coordinator, entry, desc)
                for desc in MEDIA_HUB_SENSORS
            ]
        )
        return
    if runtime.coordinator is None:
        return
    descs = list(SENSOR_DESCRIPTIONS)
    if _has_windows_remote(runtime.coordinator):
        descs.extend(WINDOWS_SENSOR_DESCRIPTIONS)
    async_add_entities(
        [LauncherSensorEntity(runtime.coordinator, desc) for desc in descs]
    )


class LauncherSensorEntity(SmartHomeLauncherEntity, SensorEntity):
    """Telemetry/status sensor entity."""

    entity_description: LauncherSensorDescription

    def __init__(
        self,
        coordinator: SmartHomeLauncherCoordinator,
        description: LauncherSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)
