"""WebSocket + polling coordinator for Media Hub add-on and Companion webhook."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

try:
    from homeassistant.helpers.update_coordinator import (  # type: ignore[attr-defined,no-redef]
        UpdateFailedUnreachable,
    )
except ImportError:  # pragma: no cover - HA < 2026.12 fallback
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc,assignment]

from .const import (
    CONF_SCAN_INTERVAL,
    CONF_SETUP_MODE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SETUP_MODE_MEDIA_HUB,
    SETUP_MODE_MEDIA_HUB_COMPANION,
)
from .exceptions import CannotConnect, InvalidAuth
from .media_hub_client import MediaHubApiClient

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class MediaHubRuntimeData:
    """Runtime data stored on ConfigEntry.runtime_data for Media Hub entries."""

    coordinator: MediaHubCoordinator
    client: MediaHubApiClient | None
    mode: str = SETUP_MODE_MEDIA_HUB
    webhook_id: str | None = None


class MediaHubCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinates Media Hub state via WS push, polling, or Companion webhook."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: MediaHubApiClient | None,
        entry: ConfigEntry,
    ) -> None:
        self.client = client
        self.entry = entry
        self.mode = str(entry.data.get(CONF_SETUP_MODE) or SETUP_MODE_MEDIA_HUB)
        self._unreachable_count = 0
        self._last_cast_poll = 0.0
        self._cast_poll_interval = 300.0
        self._normal_interval = timedelta(
            seconds=max(
                10,
                int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
            )
        )
        self._ws_task: asyncio.Task[None] | None = None
        self._pending_companion_commands: list[dict[str, Any]] = []
        self._companion_state: dict[str, Any] = {
            "status": {
                "service": "media-hub-companion",
                "capabilities": {"spotify_cdp": "companion"},
            },
            "playback": {
                "state": "idle",
                "track": None,
                "volume": 1.0,
                "is_muted": False,
            },
            "extensions": {"extensions": []},
            "cast_devices": [],
        }

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_media_hub_{entry.entry_id}",
            update_interval=self._normal_interval,
        )

    def start_ws_listener(self) -> None:
        """Start background WebSocket listener for Media Hub push events."""
        if self.mode == SETUP_MODE_MEDIA_HUB_COMPANION or self.client is None:
            return
        if self._ws_task is None or self._ws_task.done():
            self._ws_task = self.hass.async_create_background_task(
                self._ws_loop(),
                name=f"{DOMAIN}_media_hub_ws_{self.entry.entry_id}",
            )

    async def stop_ws_listener(self) -> None:
        """Cancel the background WebSocket listener task."""
        if self._ws_task and not self._ws_task.done():
            self._ws_task.cancel()
            try:
                await self._ws_task
            except asyncio.CancelledError:
                _LOGGER.debug("Media Hub WS listener task cancelled")
        self._ws_task = None

    async def _ws_loop(self) -> None:
        assert self.client is not None
        ws_url = (
            self.client.base_url.replace("http://", "ws://", 1).replace(
                "https://", "wss://", 1
            )
            + "/api/ws/ha-bridge"
        )
        backoff = 2
        while True:
            try:
                async with self.client._session.ws_connect(ws_url, heartbeat=25) as ws:  # noqa: SLF001
                    backoff = 2
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            continue
                        payload = msg.json()
                        ev_type = payload.get("type")
                        ev_data = payload.get("data") or {}
                        if self.data is None:
                            continue
                        next_data = dict(self.data)
                        if ev_type == "state_snapshot":
                            if isinstance(payload.get("playback"), dict):
                                next_data["playback"] = payload["playback"]
                            for k in (
                                "automix_mode",
                                "dsp_preset",
                                "crossfade_duration",
                            ):
                                if k in payload:
                                    next_data[k] = payload[k]
                            self.async_set_updated_data(next_data)
                        elif ev_type == "playback_state":
                            next_data["playback"] = ev_data
                            self.async_set_updated_data(next_data)
                        elif ev_type in ("extensions_updated", "pass_received"):
                            next_data["status"] = ev_data
                            self.async_set_updated_data(next_data)
            except asyncio.CancelledError:
                return
            except Exception as exc:  # noqa: BLE001
                _LOGGER.debug("Media Hub WS reconnecting in %ss: %s", backoff, exc)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60)

    def handle_companion_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Process state pushed by ha-revera-companion inside official Revera app."""
        if isinstance(payload.get("playback"), dict):
            self._companion_state["playback"] = payload["playback"]
        if isinstance(payload.get("track"), dict):
            self._companion_state["playback"]["track"] = payload["track"]
        if "state" in payload:
            self._companion_state["playback"]["state"] = payload["state"]
        self.async_set_updated_data(dict(self._companion_state))
        cmds = list(self._pending_companion_commands)
        self._pending_companion_commands.clear()
        return {"ok": True, "commands": cmds}

    def queue_companion_command(self, action: str, **kwargs: Any) -> None:
        """Queue a remote command for the next companion webhook poll."""
        self._pending_companion_commands.append({"action": action, **kwargs})

    async def _async_update_data(self) -> dict[str, Any]:
        if self.mode == SETUP_MODE_MEDIA_HUB_COMPANION or self.client is None:
            return dict(self._companion_state)
        prev = dict(self.data or {})
        results = await asyncio.gather(
            self.client.get_status(),
            self.client.get_playback_state(),
            self.client.list_extensions(),
            return_exceptions=True,
        )
        status_res, playback_res, ext_res = results

        for item in results:
            if isinstance(item, InvalidAuth):
                raise ConfigEntryAuthFailed(str(item)) from item

        status_ok = not isinstance(status_res, BaseException)
        playback_ok = not isinstance(playback_res, BaseException)
        ext_ok = not isinstance(ext_res, BaseException)

        if not status_ok and not playback_ok:
            self._unreachable_count += 1
            backoff = min(5 * (2 ** min(self._unreachable_count - 1, 6)), 300)
            self.update_interval = timedelta(seconds=backoff)
            err = status_res if isinstance(status_res, BaseException) else playback_res
            raise UpdateFailedUnreachable(f"Media Hub unreachable: {err}") from (
                err if isinstance(err, BaseException) else None
            )

        status = status_res if status_ok else dict(prev.get("status") or {})
        playback = playback_res if playback_ok else dict(prev.get("playback") or {})
        extensions = (
            ext_res if ext_ok else dict(prev.get("extensions") or {"extensions": []})
        )

        cast_devices: list[dict[str, Any]] = list(prev.get("cast_devices") or [])
        now_mono = time.monotonic()
        if now_mono - self._last_cast_poll >= self._cast_poll_interval:
            self._last_cast_poll = now_mono
            try:
                cast_devices = await asyncio.wait_for(
                    self.client.get_cast_devices(), timeout=4.0
                )
            except (CannotConnect, TimeoutError):
                _LOGGER.debug(
                    "Media Hub cast device discovery timed out; keeping cached list"
                )

        if self._unreachable_count > 0:
            self._unreachable_count = 0
            self.update_interval = self._normal_interval
        return {
            "status": status,
            "playback": playback,
            "extensions": extensions,
            "cast_devices": cast_devices,
        }
