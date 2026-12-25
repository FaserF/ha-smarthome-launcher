"""Hybrid Transport Orchestrator: MQTT -> Companion -> androidtvremote2 -> ADB."""

from __future__ import annotations

import logging
import shlex
import time
from typing import Any

from .const import (
    DEFAULT_SCREENSHOT_MIN_INTERVAL,
    TRANSPORT_ADB,
    TRANSPORT_COMPANION,
    TRANSPORT_MQTT,
    TRANSPORT_REMOTE_V2,
)
from .exceptions import CannotConnect
from .transport_adb import AdbTransport
from .transport_androidtv_remote import AndroidTvRemoteTransport
from .transport_companion import CompanionClient
from .transport_mqtt import MqttTransport

_LOGGER = logging.getLogger(__name__)

# Map generic Android TV key names to ADB keyevent integers for fallback.
_ADB_KEYEVENTS: dict[str, str] = {
    "DPAD_UP": "19",
    "DPAD_DOWN": "20",
    "DPAD_LEFT": "21",
    "DPAD_RIGHT": "22",
    "DPAD_CENTER": "23",
    "ENTER": "66",
    "BACK": "4",
    "HOME": "3",
    "MENU": "82",
    "VOLUME_UP": "24",
    "VOLUME_DOWN": "25",
    "MUTE": "164",
    "VOLUME_MUTE": "164",
    "MEDIA_PLAY_PAUSE": "85",
    "MEDIA_PLAY": "126",
    "MEDIA_PAUSE": "127",
    "MEDIA_STOP": "86",
    "MEDIA_NEXT": "87",
    "MEDIA_PREVIOUS": "88",
    "POWER": "26",
    "WAKEUP": "224",
    "SLEEP": "223",
    "SETTINGS": "176",
}


class TransportHub:
    """Routes device commands through the highest-priority healthy transport.

    Priority:
      1. MQTT (event-driven, retained state, lowest battery impact)
      2. Companion (:8765 WS/REST + on-device loopback ADB — zero :5555 contention)
      3. Android TV Remote v2 (:6466)
      4. Direct ADB (:5555 / Wireless Debugging fallback only)
    """

    def __init__(
        self,
        *,
        mqtt: MqttTransport | None = None,
        companion: CompanionClient | None = None,
        remote_v2: AndroidTvRemoteTransport | None = None,
        adb: AdbTransport | None = None,
    ) -> None:
        self.mqtt = mqtt
        self.companion = companion
        self.remote_v2 = remote_v2
        self.adb = adb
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
        if self.adb is not None and self.adb.connected:
            return TRANSPORT_ADB
        return None

    async def async_start(self) -> None:
        """Start MQTT first, then Companion/Remote v2; open ADB strictly as fallback."""
        mqtt_ok = False
        if self.mqtt is not None:
            mqtt_ok = await self.mqtt.async_connect()
        if self.companion is not None and self.companion.token:
            await self.companion.async_start_ws()
        if self.remote_v2 is not None:
            await self.remote_v2.async_connect()
        # Avoid external :5555 contention and phone battery drain when MQTT/Companion/Remote v2 work.
        if (
            self.adb is not None
            and not (mqtt_ok and self.mqtt is not None and self.mqtt.connected)
            and (self.companion is None or not self.companion.connected)
            and (self.remote_v2 is None or not self.remote_v2.connected)
        ):
            await self.adb.async_connect()

    async def async_stop(self) -> None:
        """Cleanly shut down all transports."""
        if self.mqtt is not None:
            await self.mqtt.async_disconnect()
        if self.companion is not None:
            await self.companion.async_stop_ws()
        if self.remote_v2 is not None:
            await self.remote_v2.async_disconnect()
        if self.adb is not None:
            await self.adb.async_disconnect()

    async def async_send_key(self, key: str) -> str:
        """Send a key command via MQTT -> Companion -> Remote v2 -> ADB."""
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
            try:
                await self.remote_v2.async_send_key(norm)
                return TRANSPORT_REMOTE_V2
            except CannotConnect as err:
                _LOGGER.debug("Remote v2 key fallback triggered: %s", err)
        if self.adb is not None:
            keyevent = _ADB_KEYEVENTS.get(norm, norm)
            await self.adb.async_send_key(keyevent)
            return TRANSPORT_ADB
        raise CannotConnect(f"No transport available for key {norm}")

    async def async_launch_app(self, package_name: str) -> str:
        """Launch an app via MQTT -> Companion -> Remote v2 -> ADB."""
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
            try:
                await self.remote_v2.async_launch_app(package_name)
                return TRANSPORT_REMOTE_V2
            except CannotConnect as err:
                _LOGGER.debug("Remote v2 launch fallback triggered: %s", err)
        if self.adb is not None:
            await self.adb.async_launch_app(package_name)
            return TRANSPORT_ADB
        raise CannotConnect(f"No transport available to launch {package_name}")

    async def async_media_command(self, action: str, **extra: Any) -> str:
        """Send a media command via MQTT -> Companion -> Remote v2/ADB fallback."""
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
            if media_id:
                is_uri = "://" in media_id
                if (
                    (media_type == "app" or is_uri)
                    and self.remote_v2 is not None
                    and self.remote_v2.connected
                ):
                    try:
                        await self.remote_v2.async_launch_app(media_id)
                        return TRANSPORT_REMOTE_V2
                    except CannotConnect as err:
                        _LOGGER.debug(
                            "Remote v2 play_media fallback triggered: %s", err
                        )
                if self.adb is not None:
                    if is_uri:
                        await self.adb.async_shell(
                            "am start -a android.intent.action.VIEW -d "
                            f"{shlex.quote(media_id)}"
                        )
                    else:
                        await self.adb.async_launch_app(media_id)
                    return TRANSPORT_ADB
        raise CannotConnect(f"No transport available for media command {norm}")

    async def async_shell(self, command: str) -> str:
        """Execute a shell command preferring Companion loopback ADB."""
        if self.companion is not None and self.companion.token:
            try:
                res = await self.companion.async_shell(command)
                return str(res.get("output") or res.get("stdout") or "")
            except CannotConnect as err:
                _LOGGER.debug("Companion shell fallback to direct ADB: %s", err)
        if self.adb is not None:
            return await self.adb.async_shell(command)
        raise CannotConnect("No ADB-capable transport available")

    async def async_screenshot(self) -> bytes | None:
        """Fetch a throttled on-demand PNG screenshot."""
        now = time.monotonic()
        if (
            self._last_screenshot is not None
            and (now - self._last_screenshot_at) < DEFAULT_SCREENSHOT_MIN_INTERVAL
        ):
            return self._last_screenshot
        image: bytes | None = None
        if self.companion is not None and self.companion.token:
            try:
                image = await self.companion.async_get_screenshot()
            except CannotConnect:
                image = None
        if image is None and self.adb is not None:
            image = await self.adb.async_screencap()
        if image is not None:
            self._last_screenshot = image
            self._last_screenshot_at = now
        return image

    async def async_send_text(self, text: str) -> None:
        """Send text input via Companion or ADB fallback."""
        if self.companion is not None and self.companion.token:
            try:
                await self.companion.async_send_text(text)
                return
            except CannotConnect as err:
                _LOGGER.debug(
                    "Companion send_text failed, falling back to ADB: %s", err
                )
        if self.adb is not None:
            escaped = text.replace(" ", "%s").replace('"', '\\"')
            await self.adb.async_shell(f'input text "{escaped}"')
            return
        raise CannotConnect("No transport available for text input")

    async def async_get_status_snapshot(self) -> dict[str, Any]:
        """Gather a merged status snapshot across available transports."""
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
                _LOGGER.debug("Companion poll failed, trying fallback: %s", err)
        if self.remote_v2 is not None and self.remote_v2.connected:
            snap = self.remote_v2.get_snapshot()
            snap["transport"] = TRANSPORT_REMOTE_V2
            return snap
        if self.adb is not None and await self.adb.async_connect():
            return {"transport": TRANSPORT_ADB, "local_adb_ready": True}
        raise CannotConnect("All transports unreachable")
