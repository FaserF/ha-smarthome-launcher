"""Dynamic per-device Update Store entities + integration self-update."""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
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
        mh_coord = getattr(entry.runtime_data, "media_hub_coordinator", None)
        if mh_coord is None:
            return
        created_ext: dict[str, MediaHubExtensionUpdateEntity] = {}

        @callback
        def _sync_mh_extensions() -> None:
            ext_data = (mh_coord.data or {}).get("extensions") or {}
            items = ext_data.get("extensions") or []
            new_ext_entities: list[MediaHubExtensionUpdateEntity] = []
            for raw in items:
                ext_id = str(raw.get("id") or "").strip()
                if ext_id and ext_id not in created_ext:
                    ent = MediaHubExtensionUpdateEntity(mh_coord, ext_id)
                    created_ext[ext_id] = ent
                    new_ext_entities.append(ent)
            if new_ext_entities:
                async_add_entities(new_ext_entities)

        mh_coord.async_add_listener(_sync_mh_extensions)
        _sync_mh_extensions()
        return
    created: dict[str, SmartHomeLauncherAppUpdateEntity] = {}

    @callback
    def _sync_dynamic_updates(items: dict[str, UpdateStoreItem]) -> None:
        new_entities: list[SmartHomeLauncherAppUpdateEntity] = []
        for item_id, item in items.items():
            if item.is_ha_origin():
                continue
            if item_id not in created:
                entity = SmartHomeLauncherAppUpdateEntity(coordinator, item_id)
                created[item_id] = entity
                new_entities.append(entity)
        if new_entities:
            async_add_entities(new_entities)

    coordinator.register_update_catalog_listener(_sync_dynamic_updates)
    _sync_dynamic_updates(coordinator.data.updates)


class SmartHomeLauncherAppUpdateEntity(
    SmartHomeLauncherEntity, UpdateEntity, RestoreEntity
):
    """Represents a single installed/enabled app inside the device Update Store."""

    _attr_supported_features = (
        UpdateEntityFeature.INSTALL
        | UpdateEntityFeature.PROGRESS
        | UpdateEntityFeature.RELEASE_NOTES
    )

    def __init__(self, coordinator: SmartHomeLauncherCoordinator, item_id: str) -> None:
        super().__init__(coordinator, f"update_{item_id}")
        self._item_id = item_id
        self._restored_installed: str | None = None
        self._restored_latest: str | None = None
        self._restored_attrs: dict[str, Any] = {}

    async def async_added_to_hass(self) -> None:
        """Restore last known versions across HA restarts and device standby."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is None:
            return
        attrs = dict(last.attributes or {})
        inst = attrs.get("installed_version")
        lat = attrs.get("latest_version")
        if isinstance(inst, str) and inst.strip():
            self._restored_installed = inst.strip()
        if isinstance(lat, str) and lat.strip():
            self._restored_latest = lat.strip()
        for key in (
            "source",
            "package_name",
            "phase",
            "status_message",
            "install_method",
            "last_error",
            "last_checked",
            "release_summary",
            "release_url",
        ):
            if key in attrs and attrs[key] is not None:
                self._restored_attrs[key] = attrs[key]

    @property
    def _item(self) -> UpdateStoreItem | None:
        return self.coordinator.data.updates.get(self._item_id)

    @property
    def available(self) -> bool:
        return (
            self._item is not None
            or self._restored_installed is not None
            or self._restored_latest is not None
        )

    @property
    def name(self) -> str:
        item = self._item
        return f"{item.name} Update" if item else f"{self._item_id} Update"

    @property
    def installed_version(self) -> str | None:
        item = self._item
        val = item.installed_version if item else self._restored_installed
        if val and str(val).strip():
            return str(val).strip()
        return self._restored_installed

    @property
    def latest_version(self) -> str | None:
        item = self._item
        if item is None:
            return self._restored_latest or self._restored_installed
        inst = self.installed_version
        if not item.update_available:
            return inst or item.latest_version
        return item.latest_version or inst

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
        if item is not None:
            return item.release_summary
        val = self._restored_attrs.get("release_summary")
        return str(val) if val is not None else None

    @property
    def release_url(self) -> str | None:
        item = self._item
        if item is not None:
            return item.release_url
        val = self._restored_attrs.get("release_url")
        return str(val) if val is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = self._item
        if item is None:
            return {
                "managed_by": "smarthome_launcher",
                "store_id": self._item_id,
                "source": self._restored_attrs.get("source"),
                "provider_id": self._restored_attrs.get("provider_id"),
                "category": self._restored_attrs.get("category"),
                "category_label": self._restored_attrs.get("category_label"),
                "package_name": self._restored_attrs.get("package_name"),
                "phase": self._restored_attrs.get("phase"),
                "status_message": self._restored_attrs.get("status_message"),
                "install_method": self._restored_attrs.get("install_method"),
                "last_error": self._restored_attrs.get("last_error"),
                "last_checked": self._restored_attrs.get("last_checked"),
                "cached": True,
            }
        return {
            "managed_by": "smarthome_launcher",
            "store_id": item.item_id,
            "source": item.source,
            "provider_id": item.provider_id,
            "category": item.category,
            "category_label": item.category_label,
            "package_name": item.package_name,
            "phase": item.phase,
            "status_message": item.status_message,
            "install_method": item.install_method,
            "last_error": item.last_error,
            "last_checked": item.last_checked,
            "cached": not super().available,
        }

    async def async_release_notes(self) -> str | None:
        item = self._item
        return item.release_summary if item else None

    async def async_install(
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        mqtt = getattr(self.coordinator.hub, "mqtt", None)
        if mqtt is not None and mqtt.connected:
            await mqtt.async_install_update(self._item_id)
            await self.coordinator.async_request_refresh()
            return
        companion = self.coordinator.hub.companion
        if companion is None or not companion.token:
            raise CannotConnect("MQTT or Companion transport required to install updates")
        resp = await companion.async_install_update(self._item_id, version)
        if isinstance(resp, dict) and resp.get("ok") is False:
            raise HomeAssistantError(str(resp.get("error") or "Update install failed"))
        await self.coordinator.async_request_refresh()


class MediaHubExtensionUpdateEntity(UpdateEntity):
    """Represents a Media Hub extension with update check & approve/install support."""

    _attr_supported_features = UpdateEntityFeature.INSTALL

    def __init__(self, coordinator: Any, ext_id: str) -> None:
        self._coord = coordinator
        self._ext_id = ext_id
        self._attr_unique_id = (
            f"media_hub_ext_update_{coordinator.config_entry.entry_id}_{ext_id}"
        )
        self._attr_has_entity_name = True

    def _raw(self) -> dict[str, Any] | None:
        ext_data = (self._coord.data or {}).get("extensions") or {}
        for item in ext_data.get("extensions") or []:
            if str(item.get("id") or "") == self._ext_id:
                return item
        return None

    @property
    def available(self) -> bool:
        return self._coord.last_update_success and self._raw() is not None

    @property
    def name(self) -> str:
        raw = self._raw()
        label = str((raw or {}).get("name") or self._ext_id)
        return f"{label} Extension Update"

    @property
    def installed_version(self) -> str | None:
        raw = self._raw()
        return str(raw.get("version")) if raw and raw.get("version") else None

    @property
    def latest_version(self) -> str | None:
        raw = self._raw()
        if not raw:
            return None
        pend = raw.get("pending_update")
        if isinstance(pend, dict) and pend.get("version"):
            return str(pend["version"])
        return self.installed_version

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._coord.config_entry.entry_id)},
            name=self._coord.config_entry.title,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coord.async_add_listener(self.async_write_ha_state))

    async def async_install(
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        if self._coord.client is None:
            raise HomeAssistantError("Media Hub client unavailable")
        await self._coord.client.approve_extension_update(self._ext_id)
        await self._coord.async_request_refresh()
