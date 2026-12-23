"""Number platform for Media Hub Crossfade Duration."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .media_hub_coordinator import MediaHubCoordinator, MediaHubRuntimeData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Media Hub number entities (no-op for launcher device entries)."""
    if not isinstance(entry.runtime_data, MediaHubRuntimeData):
        return
    async_add_entities([MediaHubCrossfadeNumber(entry.runtime_data.coordinator, entry)])


class MediaHubCrossfadeNumber(CoordinatorEntity[MediaHubCoordinator], NumberEntity):
    """Crossfade duration slider (0.0-20.0s) for Media Hub playback."""

    _attr_has_entity_name = True
    _attr_name = "Crossfade Duration"
    _attr_icon = "mdi:tune-variant"
    _attr_native_min_value = 0.0
    _attr_native_max_value = 20.0
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "s"
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: MediaHubCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_crossfade_duration"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Revera / FaserF",
            model="Smart Home Launcher Media Hub",
        )
        self._value = 6.0

    @property
    def native_value(self) -> float:
        data = self.coordinator.data or {}
        raw = data.get("crossfade_duration")
        if raw is None:
            return self._value
        return float(raw)

    async def async_set_native_value(self, value: float) -> None:
        self._value = max(0.0, min(20.0, float(value)))
        if self.coordinator.data is not None:
            self.coordinator.data["crossfade_duration"] = self._value
        if self.hass is not None:
            self.async_write_ha_state()
