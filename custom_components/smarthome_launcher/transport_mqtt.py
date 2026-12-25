"""Native, event-driven MQTT transport for Smart Home Launcher (primary, power-saving)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DEFAULT_MQTT_TOPIC_PREFIX
from .exceptions import CannotConnect

_LOGGER = logging.getLogger(__name__)

EventCallback = Callable[[str, dict[str, Any]], Any]


def _parse_json_obj(payload: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(payload)
        return parsed if isinstance(parsed, dict) else None
    except (ValueError, TypeError):
        return None


class MqttTransport:
    """Power-saving primary transport speaking the Launcher HaMqttBridgeService protocol.

    Uses Home Assistant's built-in ``mqtt`` integration with retained state + LWT
    availability. Zero background polling; commands are published QoS 1 on demand.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        device_id: str,
        *,
        topic_prefix: str = DEFAULT_MQTT_TOPIC_PREFIX,
        on_event: EventCallback | None = None,
    ) -> None:
        self._hass = hass
        self._device_id = device_id.strip()
        self._prefix = topic_prefix.strip().strip("/") or DEFAULT_MQTT_TOPIC_PREFIX
        self._on_event = on_event
        self._unsubs: list[Callable[[], None]] = []
        self._connected = False
        self._last_availability: str | None = None
        self._snapshot: dict[str, Any] = {}
        self._updates: dict[str, dict[str, Any]] = {}

    @property
    def base_topic(self) -> str:
        return f"{self._prefix}/{self._device_id}"

    @property
    def connected(self) -> bool:
        return self._connected and self._last_availability != "offline"

    @property
    def subscribed(self) -> bool:
        return bool(self._unsubs)

    def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._on_event is not None:
            try:
                self._on_event(event_type, data)
            except Exception as exc:  # noqa: BLE001
                _LOGGER.debug("MQTT event callback failed for %s: %s", event_type, exc)

    def _mqtt_module(self) -> Any | None:
        if "mqtt" not in self._hass.config.components:
            return None
        try:
            from homeassistant.components import mqtt as ha_mqtt

            return ha_mqtt
        except ImportError:
            return None

    async def async_connect(self) -> bool:
        """Subscribe to retained Launcher state & LWT topics (no polling)."""
        if self._unsubs:
            return self.connected
        ha_mqtt = self._mqtt_module()
        if ha_mqtt is None:
            _LOGGER.debug(
                "HA MQTT integration not loaded; skipping MQTT transport for %s",
                self._device_id,
            )
            return False

        base = self.base_topic
        subscriptions: tuple[str, ...] = (
            f"{base}/availability",
            f"{base}/media_player/state",
            f"{base}/media_player/attributes",
            f"{base}/remote/state",
            f"{base}/sensor/foreground_app/state",
            f"{base}/binary_sensor/local_adb/state",
            f"{base}/binary_sensor/accessibility/state",
            f"{base}/text/home_banner/state",
            f"{base}/update/+/state",
        )
        try:
            for topic in subscriptions:
                unsub = await ha_mqtt.async_subscribe(
                    self._hass, topic, self._handle_message, qos=1
                )
                self._unsubs.append(unsub)
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("MQTT subscribe failed for %s: %s", self._device_id, exc)
            await self.async_disconnect()
            return False
        return True

    async def async_disconnect(self) -> None:
        """Unsubscribe cleanly from all device MQTT topics."""
        for unsub in self._unsubs:
            try:
                unsub()
            except Exception as exc:  # noqa: BLE001
                _LOGGER.debug("MQTT unsubscribe error: %s", exc)
        self._unsubs.clear()
        self._connected = False

    def _handle_message(self, msg: Any) -> None:
        topic = str(getattr(msg, "topic", "") or "")
        raw_payload = getattr(msg, "payload", "")
        payload = (
            raw_payload.decode("utf-8", errors="replace")
            if isinstance(raw_payload, (bytes, bytearray))
            else str(raw_payload)
        ).strip()
        prefix = f"{self.base_topic}/"
        if not topic.startswith(prefix):
            return
        sub = topic[len(prefix) :]
        if sub == "availability":
            self._last_availability = payload.lower()
            self._connected = self._last_availability == "online"
            self._emit("availability", {"online": self._connected})
            return

        self._connected = True
        if sub == "media_player/state":
            self._snapshot["media_state"] = payload
            self._snapshot["screen_on"] = payload.lower() != "standby"
            self._emit("state", {"media_state": payload})
        elif sub == "media_player/attributes":
            obj = _parse_json_obj(payload)
            if obj is not None:
                self._snapshot.update(obj)
                self._emit("state", obj)
        elif sub == "remote/state":
            screen_on = payload.upper() == "ON"
            self._snapshot["screen_on"] = screen_on
            self._emit("state", {"screen_on": screen_on})
        elif sub == "sensor/foreground_app/state":
            self._snapshot["foreground_app"] = payload or None
            self._emit("state", {"foreground_app": payload or None})
        elif sub == "binary_sensor/local_adb/state":
            ready = payload.upper() == "ON"
            self._snapshot["local_adb_ready"] = ready
            self._emit("state", {"local_adb_ready": ready})
        elif sub == "binary_sensor/accessibility/state":
            ready = payload.upper() == "ON"
            self._snapshot["accessibility_ready"] = ready
            self._emit("state", {"accessibility_ready": ready})
        elif sub == "text/home_banner/state":
            self._snapshot["home_banner_text"] = payload
            self._emit("state", {"home_banner_text": payload})
        elif sub.startswith("update/") and sub.endswith("/state"):
            target = sub.split("/", 2)[1]
            obj = _parse_json_obj(payload)
            if obj is not None and target:
                obj.setdefault("id", target)
                obj.setdefault("name", target.replace("_", " ").title())
                self._updates[target] = obj
                self._emit("update_item", obj)

    async def _publish(
        self, subtopic: str, payload: str | dict[str, Any], *, retain: bool = False
    ) -> None:
        ha_mqtt = self._mqtt_module()
        if ha_mqtt is None or not self.subscribed:
            raise CannotConnect("MQTT transport unavailable")
        body = json.dumps(payload) if isinstance(payload, dict) else str(payload)
        await ha_mqtt.async_publish(
            self._hass, f"{self.base_topic}/{subtopic}", body, qos=1, retain=retain
        )

    async def async_send_key(self, key: str) -> None:
        """Publish a remote key command over MQTT."""
        await self._publish("remote/command", {"command": key.strip().upper()})

    async def async_launch_app(self, package_name: str) -> None:
        """Launch an Android app package via MQTT."""
        await self._publish(
            "remote/command", {"command": "LAUNCH_APP", "package": package_name}
        )

    async def async_send_text(self, text: str) -> None:
        """Send text input via MQTT (Accessibility/loopback ADB on device)."""
        await self._publish("remote/command", {"command": "INPUT_TEXT", "text": text})

    async def async_media_command(self, action: str, **extra: Any) -> None:
        """Publish a media playback command over MQTT."""
        await self._publish("media_player/command", {"action": action, **extra})

    async def async_press_button(self, button_key: str) -> None:
        """Trigger a launcher button action (check_updates, screensaver, backup, restore)."""
        await self._publish(f"button/{button_key}/press", "PRESS")

    async def async_install_update(self, target_id: str) -> None:
        """Trigger an update install over MQTT."""
        await self._publish(f"update/{target_id}/install", "INSTALL")

    async def async_set_banner(self, text: str) -> None:
        """Update home screen banner text via MQTT."""
        await self._publish("text/home_banner/set", text, retain=True)

    def get_snapshot(self) -> dict[str, Any]:
        """Return latest event-driven MQTT snapshot with cached updates."""
        snap = dict(self._snapshot)
        if self._updates:
            snap["updates"] = list(self._updates.values())
        return snap
