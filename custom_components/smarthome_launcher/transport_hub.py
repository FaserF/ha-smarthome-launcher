"""Hybrid Zero-HA-ADB Transport Orchestrator: MQTT -> Companion -> androidtvremote2.

Home Assistant NEVER opens an external ADB socket. Privileged commands (shell,
file transfer, learn_sendevent, APK install, debloat) execute natively inside the
installed SmartHome Launcher APK via Companion :8765 (which uses Android APIs first
and ephemeral 15s on-device self-ADB strictly when unavoidable).
"""

from __future__ import annotations

import logging
import time
from typing import Any

from .const import (
    DEFAULT_SCREENSHOT_MIN_INTERVAL,
    TRANSPORT_COMPANION,
    TRANSPORT_MQTT,
    TRANSPORT_REMOTE_V2,
)
from .exceptions import CannotConnect
from .transport_androidtv_remote import AndroidTvRemoteTransport
from .transport_companion import CompanionClient
from .transport_mqtt import MqttTransport

_LOGGER = logging.getLogger(__name__)


class TransportHub:
    """Routes device commands through native APK transports (zero external ADB)."""

    def __init__(
        self,
        *,
        mqtt: MqttTransport | None = None,
        companion: CompanionClient | None = None,
        remote_v2: AndroidTvRemoteTransport | None = None,
    ) -> None:
        self.mqtt = mqtt
        self.companion = companion
        self.remote_v2 = remote_v2
        self._last_screenshot_at = 0.0
        self._last_screenshot: bytes | None = None

    @property
    def active_transport(self) -> str | None:
        """Return the highest-priority connected transport name."""
        if self.mqtt is not None and self.mqtt.connected:
            return TRANSPORT_MQTT
        if self.companion is not None and self.companion.connected:
            return TRANSPORT_COMPANION
        if self.remote_v2 is not None and self.remote_v2.connected:
            return TRANSPORT_REMOTE_V2
        return None

    async def async_start(self) -> None:
        """Start MQTT, Companion WS, and optional Android TV Remote v2."""
        if self.mqtt is not None:
            await self.mqtt.async_connect()
        if self.companion is not None and self.companion.token:
            await self.companion.async_start_ws()
        if self.remote_v2 is not None:
            await self.remote_v2.async_connect()

    async def async_stop(self) -> None:
        """Cleanly shut down all native transports."""
        if self.mqtt is not None:
            await self.mqtt.async_disconnect()
        if self.companion is not None:
            await self.companion.async_stop_ws()
        if self.remote_v2 is not None:
            await self.remote_v2.async_disconnect()

    async def async_send_key(self, key: str) -> str:
        """Send a key command via MQTT -> Companion -> Remote v2."""
        norm = key.strip().upper()
        if self.mqtt is not None and self.mqtt.connected:
            try:
                await self.mqtt.async_send_key(norm)
                return TRANSPORT_MQTT
            except CannotConnect as err:
                _LOGGER.debug("MQTT key fallback triggered: %s", err)
        if self.companion is not None and self.companion.token:
            try:
                await self.companion.async_send_key(norm)
                return TRANSPORT_COMPANION
            except CannotConnect as err:
                _LOGGER.debug("Companion key fallback triggered: %s", err)
        if self.remote_v2 is not None and self.remote_v2.connected:
            await self.remote_v2.async_send_key(norm)
            return TRANSPORT_REMOTE_V2
        raise CannotConnect(f"No native transport available for key {norm}")

    async def async_launch_app(self, package_name: str) -> str:
        """Launch an app via MQTT -> Companion -> Remote v2."""
        if self.mqtt is not None and self.mqtt.connected:
            try:
                await self.mqtt.async_launch_app(package_name)
                return TRANSPORT_MQTT
            except CannotConnect as err:
                _LOGGER.debug("MQTT launch fallback triggered: %s", err)
        if self.companion is not None and self.companion.token:
            try:
                await self.companion.async_launch_app(package_name)
                return TRANSPORT_COMPANION
            except CannotConnect as err:
                _LOGGER.debug("Companion launch fallback triggered: %s", err)
        if self.remote_v2 is not None and self.remote_v2.connected:
            await self.remote_v2.async_launch_app(package_name)
            return TRANSPORT_REMOTE_V2
        raise CannotConnect(f"No native transport available to launch {package_name}")

    async def async_media_command(self, action: str, **extra: Any) -> str:
        """Send a media command via MQTT -> Companion -> Remote v2."""
        norm = action.strip().lower()
        if self.mqtt is not None and self.mqtt.connected:
            try:
                await self.mqtt.async_media_command(norm, **extra)
                return TRANSPORT_MQTT
            except CannotConnect as err:
                _LOGGER.debug("MQTT media command fallback triggered: %s", err)
        if self.companion is not None and self.companion.token:
            try:
                await self.companion.async_media_command(norm, **extra)
                return TRANSPORT_COMPANION
            except CannotConnect as err:
                _LOGGER.debug("Companion media command fallback triggered: %s", err)
        if norm == "play_media":
            media_id = str(extra.get("media_id") or "").strip()
            media_type = str(extra.get("media_type") or "").strip().lower()
            if (
                media_id
                and (media_type == "app" or "://" in media_id)
                and self.remote_v2 is not None
                and self.remote_v2.connected
            ):
                await self.remote_v2.async_launch_app(media_id)
                return TRANSPORT_REMOTE_V2
        raise CannotConnect(f"No native transport available for media command {norm}")

    async def async_shell(self, command: str) -> str:
        """Execute a shell command on-device via the installed APK Companion API."""
        if self.companion is not None and self.companion.token:
            res = await self.companion.async_shell(command)
            return str(res.get("output") or res.get("stdout") or "")
        raise CannotConnect(
            "SmartHome Launcher APK Companion transport required for shell commands (HA does not open external ADB)"
        )

    async def async_download_file(self, device_path: str) -> bytes:
        """Download a file from the device via Companion API."""
        if self.companion is not None and self.companion.token:
            return await self.companion.async_download_file(device_path)
        raise CannotConnect("Companion transport required for device file download")

    async def async_upload_file(self, device_path: str, payload: bytes) -> dict[str, Any]:
        """Upload a file to the device via Companion API."""
        if self.companion is not None and self.companion.token:
            return await self.companion.async_upload_file(device_path, payload)
        raise CannotConnect("Companion transport required for device file upload")

    async def async_learn_sendevent(self, duration_s: int = 8) -> dict[str, Any]:
        """Capture a getevent burst on-device via APK Companion 15s self-ADB."""
        if self.companion is not None and self.companion.token:
            return await self.companion.async_learn_sendevent(duration_s=duration_s)
        raise CannotConnect("Companion transport required for learn_sendevent")

    async def async_screenshot(self) -> bytes | None:
        """Fetch a throttled on-demand PNG screenshot via Companion API."""
        now = time.monotonic()
        if (
            self._last_screenshot is not None
            and (now - self._last_screenshot_at) < DEFAULT_SCREENSHOT_MIN_INTERVAL
        ):
            return self._last_screenshot
        if self.companion is not None and self.companion.token:
            try:
                image = await self.companion.async_get_screenshot()
                if image is not None:
                    self._last_screenshot = image
                    self._last_screenshot_at = now
                return image
            except CannotConnect:
                return None
        return None

    async def async_send_text(self, text: str) -> None:
        """Send text input via Companion API."""
        if self.companion is not None and self.companion.token:
            await self.companion.async_send_text(text)
            return
        raise CannotConnect("Companion transport required for text input")

    async def async_get_status_snapshot(self) -> dict[str, Any]:
        """Gather a merged status snapshot across native push transports."""
        if self.mqtt is not None and self.mqtt.connected:
            snap = self.mqtt.get_snapshot()
            snap["transport"] = TRANSPORT_MQTT
            return snap
        if self.companion is not None and self.companion.token:
            try:
                info = await self.companion.async_get_info()
                vitals = await self.companion.async_get_vitals()
                return {**info, "vitals": vitals, "transport": TRANSPORT_COMPANION}
            except CannotConnect as err:
                _LOGGER.debug("Companion poll failed, trying Remote v2: %s", err)
        if self.remote_v2 is not None and self.remote_v2.connected:
            snap = self.remote_v2.get_snapshot()
            snap["transport"] = TRANSPORT_REMOTE_V2
            return snap
        raise CannotConnect("All native transports unreachable")
