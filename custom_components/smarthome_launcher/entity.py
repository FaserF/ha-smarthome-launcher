"""Base entity for Smart Home Launcher platforms."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmartHomeLauncherCoordinator


class SmartHomeLauncherEntity(CoordinatorEntity[SmartHomeLauncherCoordinator]):
    """Shared base entity linking all entities to the device registry entry."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SmartHomeLauncherCoordinator, key: str) -> None:
        super().__init__(coordinator)
        state = coordinator.data
        self._attr_unique_id = f"{state.device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, state.device_id)},
            name=state.device_name,
            manufacturer="FaserF",
            model=f"Smart Home Launcher ({state.device_class})",
            sw_version=state.launcher_version,
        )

    @property
    def available(self) -> bool:
        """Return True when the coordinator has live device data."""
        return super().available and self.coordinator.data.online
