"""Dynamic per-device Update Store entities + integration self-update."""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import SmartHomeLauncherCoordinator
from .entity import SmartHomeLauncherEntity
from .exceptions import CannotConnect
from .models import UpdateStoreItem
from .self_update_base import async_setup_self_update


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up integration self-update and dynamic Launcher Update Store entities."""
    await async_setup_self_update(hass, entry, async_add_entities)

    coordinator = entry.runtime_data.coordinator
    if coordinator is None:
        return
    created: dict[str, SmartHomeLauncherAppUpdateEntity] = {}

    @callback
    def _sync_dynamic_updates(items: dict[str, UpdateStoreItem]) -> None:
        new_entities: list[SmartHomeLauncherAppUpdateEntity] = []
        for item_id in items:
            if item_id not in created:
                entity = SmartHomeLauncherAppUpdateEntity(coordinator, item_id)
                created[item_id] = entity
                new_entities.append(entity)
        if new_entities:
            async_add_entities(new_entities)

    coordinator.register_update_catalog_listener(_sync_dynamic_updates)
    _sync_dynamic_updates(coordinator.data.updates)


class SmartHomeLauncherAppUpdateEntity(SmartHomeLauncherEntity, UpdateEntity):
    """Represents a single installed/enabled app inside the device Update Store."""

    _attr_supported_features = (
        UpdateEntityFeature.INSTALL
        | UpdateEntityFeature.PROGRESS
        | UpdateEntityFeature.RELEASE_NOTES
    )

    def __init__(self, coordinator: SmartHomeLauncherCoordinator, item_id: str) -> None:
        super().__init__(coordinator, f"update_{item_id}")
        self._item_id = item_id

    @property
    def _item(self) -> UpdateStoreItem | None:
        return self.coordinator.data.updates.get(self._item_id)

    @property
    def available(self) -> bool:
        return super().available and self._item is not None

    @property
    def name(self) -> str:
        item = self._item
        return f"{item.name} Update" if item else f"{self._item_id} Update"

    @property
    def installed_version(self) -> str | None:
        item = self._item
        return item.installed_version if item else None

    @property
    def latest_version(self) -> str | None:
        item = self._item
        if item is None:
            return None
        if not item.update_available:
            return item.installed_version or item.latest_version
        return item.latest_version or item.installed_version

    @property
    def in_progress(self) -> bool:
        item = self._item
        return bool(item and item.in_progress)

    @property
    def update_percentage(self) -> int | None:
        item = self._item
        if item is None or not item.in_progress:
            return None
        return item.progress

    @property
    def release_summary(self) -> str | None:
        item = self._item
        return item.release_summary if item else None

    @property
    def release_url(self) -> str | None:
        item = self._item
        return item.release_url if item else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = self._item
        if item is None:
            return {}
        return {
            "store_id": item.item_id,
            "source": item.source,
            "package_name": item.package_name,
            "phase": item.phase,
            "status_message": item.status_message,
            "install_method": item.install_method,
            "last_error": item.last_error,
            "last_checked": item.last_checked,
        }

    async def async_release_notes(self) -> str | None:
        item = self._item
        return item.release_summary if item else None

    async def async_install(
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        companion = self.coordinator.hub.companion
        if companion is None or not companion.token:
            raise CannotConnect("Companion transport required to install updates")
        resp = await companion.async_install_update(self._item_id, version)
        if isinstance(resp, dict) and resp.get("ok") is False:
            raise HomeAssistantError(str(resp.get("error") or "Update install failed"))
        await self.coordinator.async_request_refresh()
