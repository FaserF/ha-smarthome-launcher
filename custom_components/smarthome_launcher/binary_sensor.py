"""Binary sensor entities for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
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


def _read_bool(state: Any, key: str) -> bool:
    val = getattr(state, key, None)
    if val is not None:
        return bool(val)
    vitals = getattr(state, "vitals", None)
    if vitals is not None:
        val = getattr(vitals, key, None)
        if val is not None:
            return bool(val)
    extra = getattr(state, "os_vitals", None)
    if isinstance(extra, dict) and key in extra:
        return bool(extra[key])
    return False


@dataclass(frozen=True, kw_only=True)
class LauncherBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a Smart Home Launcher binary sensor."""

    value_fn: Callable[[LauncherState], bool]


BINARY_SENSOR_DESCRIPTIONS: tuple[LauncherBinarySensorDescription, ...] = (
    LauncherBinarySensorDescription(
        key="online",
        translation_key="online",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value_fn=lambda d: d.online,
    ),
    LauncherBinarySensorDescription(
        key="screen_on",
        translation_key="screen_on",
        value_fn=lambda d: d.vitals.screen_on is True,
    ),
    LauncherBinarySensorDescription(
        key="media_playing",
        translation_key="media_playing",
        value_fn=lambda d: (d.media.state or "").lower() == "playing",
    ),
    LauncherBinarySensorDescription(
        key="local_adb_ready",
        translation_key="local_adb_ready",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.local_adb_ready,
    ),
    LauncherBinarySensorDescription(
        key="accessibility_ready",
        translation_key="accessibility_ready",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.vitals.accessibility_ready,
    ),
    LauncherBinarySensorDescription(
        key="ambilight_active",
        translation_key="ambilight_active",
        value_fn=lambda d: d.vitals.ambilight_active,
    ),
    LauncherBinarySensorDescription(
        key="update_available",
        translation_key="update_available",
        device_class=BinarySensorDeviceClass.UPDATE,
        value_fn=lambda d: any(u.update_available for u in d.updates.values()),
    ),
)

WINDOWS_BINARY_SENSOR_DESCRIPTIONS: tuple[LauncherBinarySensorDescription, ...] = (
    LauncherBinarySensorDescription(
        key="ac_online",
        translation_key="ac_online",
        device_class=BinarySensorDeviceClass.POWER,
        value_fn=lambda d: _read_bool(d, "ac_online"),
    ),
    LauncherBinarySensorDescription(
        key="focus_assist_busy",
        translation_key="focus_assist_busy",
        value_fn=lambda d: _read_bool(d, "focus_assist_busy"),
    ),
    LauncherBinarySensorDescription(
        key="mcp_available",
        translation_key="mcp_available",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _read_bool(d, "mcp_available"),
    ),
    LauncherBinarySensorDescription(
        key="remote_kill_switch",
        translation_key="remote_kill_switch",
        device_class=BinarySensorDeviceClass.SAFETY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _read_bool(d, "remote_kill_switch"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensor entities."""
    runtime = entry.runtime_data
    if runtime.media_hub_coordinator is not None:
        from .media_hub_entities import MediaHubAdMuteBinarySensor

        async_add_entities(
            [MediaHubAdMuteBinarySensor(runtime.media_hub_coordinator, entry)]
        )
        return
    if runtime.coordinator is None:
        return
    descs = list(BINARY_SENSOR_DESCRIPTIONS)
    if _has_windows_remote(runtime.coordinator):
        descs.extend(WINDOWS_BINARY_SENSOR_DESCRIPTIONS)
    async_add_entities(
        [LauncherBinarySensorEntity(runtime.coordinator, desc) for desc in descs]
    )


class LauncherBinarySensorEntity(SmartHomeLauncherEntity, BinarySensorEntity):
    """Status binary sensor entity."""

    entity_description: LauncherBinarySensorDescription

    def __init__(
        self,
        coordinator: SmartHomeLauncherCoordinator,
        description: LauncherBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        if self.entity_description.key == "online":
            return True
        return super().available

    @property
    def is_on(self) -> bool:
        return self.entity_description.value_fn(self.coordinator.data)
