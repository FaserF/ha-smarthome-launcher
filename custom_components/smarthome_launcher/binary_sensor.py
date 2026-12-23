"""Binary sensor entities for Smart Home Launcher."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import SmartHomeLauncherCoordinator
from .entity import SmartHomeLauncherEntity
from .models import LauncherState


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
    if runtime.coordinator is not None:
        async_add_entities(
            [
                LauncherBinarySensorEntity(runtime.coordinator, desc)
                for desc in BINARY_SENSOR_DESCRIPTIONS
            ]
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
