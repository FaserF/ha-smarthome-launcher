"""v2 sync and remote-settings WebSocket commands for Smart Home Launcher."""

from __future__ import annotations

import fnmatch
from collections.abc import Callable
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_SYNC_ENTITY_ALLOWLIST,
    CONF_SYNC_EXCLUDED_ENTITIES,
    DOMAIN,
)
from .remote_settings_relay import (
    async_broadcast_settings_push,
    async_fetch_remote_settings_schema,
    async_mutate_remote_setting,
    list_fleet_devices,
    resolve_pending_response,
)
from .ws_api_handlers import _ws
from .ws_sync import (
    async_get_synced_settings,
    async_list_backups,
    async_record_backup_metadata,
    async_save_synced_settings,
)


def register_v2_sync_commands(
    hass: HomeAssistant,
    verify_ws_device: Callable[[HomeAssistant, str, str], Any | None],
) -> None:
    """Register v2 snapshot, sync, backup, and remote-settings WS commands."""

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/updates_snapshot",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("updates"): list,
        }
    )
    @callback
    def _ws_updates_snapshot(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        coord.apply_updates_snapshot(msg["updates"])
        connection.send_result(
            msg["id"], {"ok": True, "count": len(coord.data.updates)}
        )

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/update_progress",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("id"): str,
            vol.Optional("item_id"): str,
            vol.Optional("in_progress", default=True): bool,
            vol.Optional("percent"): vol.Any(int, float, None),
            vol.Optional("progress"): vol.Any(int, float, None),
            vol.Optional("installed_version"): vol.Any(str, None),
            vol.Optional("latest_version"): vol.Any(str, None),
            vol.Optional("update_available"): vol.Any(bool, None),
            vol.Optional("phase"): vol.Any(str, None),
            vol.Optional("status_message"): vol.Any(str, None),
            vol.Optional("install_method"): vol.Any(str, None),
            vol.Optional("last_error"): vol.Any(str, None),
            vol.Optional("last_checked"): vol.Any(str, int, float, None),
            vol.Optional("name"): vol.Any(str, None),
            vol.Optional("title"): vol.Any(str, None),
        }
    )
    @callback
    def _ws_update_progress(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        coord.apply_update_progress(msg)
        connection.send_result(msg["id"], {"ok": True})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/ambilight_palette",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("active", default=True): bool,
            vol.Optional("rgb"): list,
            vol.Optional("avg_rgb"): list,
            vol.Optional("segments"): list,
            vol.Optional("wallpaper_id"): str,
            vol.Optional("transition"): vol.Any(int, float),
        }
    )
    @websocket_api.async_response
    async def _ws_ambilight_palette(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        runtime = coord.config_entry.runtime_data
        result = await runtime.ambilight.async_handle_palette(msg)
        coord.data.vitals.ambilight_active = runtime.ambilight.active
        coord.async_set_updated_data(coord.data)
        connection.send_result(msg["id"], result)

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/sync_delta",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("entity_ids"): list,
        }
    )
    @callback
    def _ws_sync_delta(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        allowlist = list(
            msg.get("entity_ids")
            or coord.config_entry.options.get(CONF_SYNC_ENTITY_ALLOWLIST)
            or []
        )
        raw_excl = str(coord.config_entry.options.get(CONF_SYNC_EXCLUDED_ENTITIES, "") or "")
        excl_patterns = [
            p.strip().lower()
            for p in raw_excl.replace("\n", ",").replace(";", ",").split(",")
            if p.strip()
        ]
        ent_reg = er.async_get(hass)
        states: list[dict[str, Any]] = []
        for eid in allowlist[:200]:
            eid_str = str(eid)
            eid_low = eid_str.lower()
            if any(
                fnmatch.fnmatchcase(eid_low, p) if ("*" in p or "?" in p) else eid_low == p
                for p in excl_patterns
            ):
                continue
            entry = ent_reg.async_get(eid_str)
            if entry is not None and (entry.disabled_by is not None or entry.hidden_by == "user"):
                continue
            st = hass.states.get(eid_str)
            if st is not None and not st.attributes.get("restored", False):
                states.append(
                    {
                        "entity_id": st.entity_id,
                        "state": st.state,
                        "last_changed": st.last_changed.isoformat(),
                        "hidden_by": entry.hidden_by if entry is not None else None,
                    }
                )
        connection.send_result(
            msg["id"],
            {"ok": True, "states": states, "excluded_entities": excl_patterns},
        )

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/exclusions",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("excluded_entities"): list,
        }
    )
    @callback
    def _ws_exclusions(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        if "excluded_entities" in msg:
            cleaned = [
                str(p).strip().lower()
                for p in (msg["excluded_entities"] or [])
                if str(p).strip()
            ]
            opts = {**coord.config_entry.options, CONF_SYNC_EXCLUDED_ENTITIES: ",".join(cleaned)}
            hass.config_entries.async_update_entry(coord.config_entry, options=opts)
            connection.send_result(msg["id"], {"ok": True, "excluded_entities": cleaned})
            return
        raw_excl = str(coord.config_entry.options.get(CONF_SYNC_EXCLUDED_ENTITIES, "") or "")
        excl = [
            p.strip().lower()
            for p in raw_excl.replace("\n", ",").replace(";", ",").split(",")
            if p.strip()
        ]
        connection.send_result(msg["id"], {"ok": True, "excluded_entities": excl})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/settings_sync",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("settings"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_settings_sync(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        if "settings" in msg:
            saved = await async_save_synced_settings(
                hass, msg["device_id"], msg["settings"]
            )
            connection.send_result(msg["id"], {"ok": True, "settings": saved})
        else:
            all_settings = await async_get_synced_settings(hass)
            connection.send_result(msg["id"], {"ok": True, "devices": all_settings})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/backup_sync",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Optional("metadata"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_backup_sync(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        coord = verify_ws_device(hass, msg["device_id"], msg["device_secret"])
        if coord is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        if "metadata" in msg:
            meta = await async_record_backup_metadata(
                hass, msg["device_id"], msg["metadata"]
            )
            coord.data.last_backup_at = str(meta.get("created_at") or "")
            coord.async_set_updated_data(coord.data)
            connection.send_result(msg["id"], {"ok": True, "backup": meta})
        else:
            items = await async_list_backups(hass, msg["device_id"])
            connection.send_result(msg["id"], {"ok": True, "backups": items})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/fleet_devices",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
        }
    )
    @callback
    def _ws_fleet_devices(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        connection.send_result(msg["id"], {"ok": True, "devices": list_fleet_devices(hass)})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/remote_settings_get",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
        }
    )
    @websocket_api.async_response
    async def _ws_remote_settings_get(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        try:
            schema = await async_fetch_remote_settings_schema(hass, msg["target_device_id"])
            connection.send_result(msg["id"], {"ok": True, "schema": schema})
        except RuntimeError as err:
            connection.send_error(msg["id"], "device_unreachable", str(err))

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/remote_settings_mutate",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("target_device_id"): str,
            vol.Required("mutation"): dict,
        }
    )
    @websocket_api.async_response
    async def _ws_remote_settings_mutate(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        res = await async_mutate_remote_setting(
            hass, msg["target_device_id"], msg["mutation"]
        )
        connection.send_result(msg["id"], res)

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/settings_schema_response",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("request_id"): str,
            vol.Required("payload"): dict,
        }
    )
    @callback
    def _ws_settings_schema_response(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        resolved = resolve_pending_response(hass, msg["request_id"], msg["payload"])
        connection.send_result(msg["id"], {"ok": True, "resolved": resolved})

    @_ws(
        {
            vol.Required("type"): f"{DOMAIN}/settings_schema_push",
            vol.Required("device_id"): str,
            vol.Required("device_secret"): str,
            vol.Required("revision"): int,
            vol.Optional("schema"): dict,
            vol.Optional("changed_entries"): list,
        }
    )
    @callback
    def _ws_settings_schema_push(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        if verify_ws_device(hass, msg["device_id"], msg["device_secret"]) is None:
            connection.send_error(
                msg["id"], "unauthorized", "Invalid device credentials"
            )
            return
        sent = async_broadcast_settings_push(hass, msg["device_id"], msg)
        connection.send_result(msg["id"], {"ok": True, "broadcast_count": sent})

    for handler in (
        _ws_updates_snapshot,
        _ws_update_progress,
        _ws_ambilight_palette,
        _ws_sync_delta,
        _ws_settings_sync,
        _ws_backup_sync,
        _ws_fleet_devices,
        _ws_remote_settings_get,
        _ws_remote_settings_mutate,
        _ws_settings_schema_response,
        _ws_settings_schema_push,
    ):
        websocket_api.async_register_command(hass, handler)
