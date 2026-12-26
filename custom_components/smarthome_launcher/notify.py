"""Rich v2 Notify entity with full HA Companion parity for Smart Home Launcher."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .briefing import CANONICAL_TOPICS, TOPIC_BADGES, _normalize_du_form
from .const import (
    DATA_PENDING_NOTIFICATIONS,
    DEVICE_CLASS_WINDOWS_DESKTOP,
    MAX_NOTIFICATION_MSG_LEN,
    MAX_NOTIFICATION_TITLE_LEN,
)
from .entity import SmartHomeLauncherEntity
from .exceptions import CannotConnect, CommandTimeout
from .ws_api import async_send_device_command

_LOGGER = logging.getLogger(__name__)
_WINDOWS_CAPS = frozenset({"remote_agent", "mcp", "windows_remote", "remote_v2"})


def _has_windows_remote(coordinator: Any) -> bool:
    entry = getattr(coordinator, "config_entry", None)
    data = getattr(coordinator, "data", None)
    dclass = str(
        getattr(data, "device_class", None)
        or (getattr(entry, "data", {}) or {}).get("device_class", "")
    ).lower()
    caps = {str(c).lower() for c in (getattr(data, "capabilities", None) or ())}
    return dclass == DEVICE_CLASS_WINDOWS_DESKTOP or bool(caps & _WINDOWS_CAPS)

TRIAGE_TIERS: tuple[str, ...] = ("silent", "ambient", "normal", "digest", "urgent", "critical")
DEFAULT_FEEDBACK_ACTIONS: tuple[dict[str, str], ...] = (
    {"id": "fb:up", "label": "👍 Hilfreich"},
    {"id": "fb:snooze_2h", "label": "⏰ 2h Snooze"},
    {"id": "fb:less", "label": "🔇 Weniger"},
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Smart Home Launcher notify entity."""
    coord = entry.runtime_data.coordinator
    if coord is not None:
        async_add_entities([SmartHomeLauncherNotifyEntity(coord)])


def _normalize_actions(raw_actions: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for raw in raw_actions or []:
        if not isinstance(raw, dict):
            continue
        aid = str(raw.get("id") or raw.get("action") or "").strip()
        label = str(raw.get("label") or raw.get("title") or aid).strip()
        if not aid or not label:
            continue
        item: dict[str, Any] = {"id": aid, "label": label}
        if raw.get("url") or raw.get("uri"):
            item["url"] = str(raw.get("url") or raw.get("uri"))
        if raw.get("destructive"):
            item["destructive"] = True
        if raw.get("reply") or raw.get("is_inline_reply") or aid.upper() == "REPLY":
            item["is_inline_reply"] = True
            item["reply_hint"] = str(raw.get("reply_hint") or "Reply…")
        if raw.get("copy_text"):
            item["copy_text"] = str(raw["copy_text"])[:256]
        normalized.append(item)
    return normalized


def build_notify_payload(
    message: str,
    title: str | None = None,
    *,
    topic: str = "smarthome",
    tag: str | None = None,
    replace_tag: str | None = None,
    triage_tier: str = "normal",
    expandable_details: str | None = None,
    copy_buttons: list[dict[str, str]] | None = None,
    actions: list[dict[str, Any]] | None = None,
    feedback: bool | None = None,
    effect: str | None = None,
    notice_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a canonical v2 NotificationEnvelope payload with full HA Companion parity."""
    data = extra or {}
    clear_flag = message.strip().lower() == "clear_notification" or bool(data.get("clear_notification"))
    resolved_topic = topic if topic in CANONICAL_TOPICS or topic in ("wellbeing", "media", "updates") else "assistant"
    raw_tier = str(data.get("triage_tier") or triage_tier or "normal").lower()
    if data.get("importance") == "high" and raw_tier == "normal":
        raw_tier = "urgent"
    resolved_tier = raw_tier if raw_tier in TRIAGE_TIERS else "normal"
    effective_tag = (replace_tag or tag or data.get("replace_tag") or data.get("tag") or "").strip() or None
    nid = notice_id or effective_tag or uuid.uuid4().hex[:16]
    clean_title = _normalize_du_form((title or "")[:MAX_NOTIFICATION_TITLE_LEN])
    clean_msg = "" if clear_flag else _normalize_du_form(message[:MAX_NOTIFICATION_MSG_LEN])

    include_fb = (resolved_tier == "normal" and not clear_flag) if feedback is None else bool(feedback)
    final_actions = _normalize_actions(actions if actions is not None else data.get("actions"))
    if include_fb and not final_actions:
        final_actions = [dict(a) for a in DEFAULT_FEEDBACK_ACTIONS]

    payload: dict[str, Any] = {
        "id": nid,
        "title": clean_title,
        "message": clean_msg,
        "parse_mode": "HTML",
        "topic": resolved_topic,
        "source": str(data.get("source") or "ha"),
        "badge": TOPIC_BADGES.get(resolved_topic, "✨ Assistenz"),
        "triage_tier": resolved_tier,
        "feedback": include_fb,
        "clear_notification": clear_flag,
    }
    if effective_tag:
        payload["tag"] = effective_tag
    if replace_tag or data.get("replace_tag"):
        payload["replace_tag"] = str(replace_tag or data.get("replace_tag")).strip()
    if clear_flag and effective_tag:
        payload["dismiss_id"] = effective_tag
    if expandable_details or data.get("expandable_details"):
        payload["expandable_details"] = _normalize_du_form(str(expandable_details or data.get("expandable_details"))[:2000])
    if copy_buttons:
        payload["copy_buttons"] = copy_buttons
    if final_actions:
        payload["actions"] = final_actions
    if effect or data.get("effect"):
        payload["effect"] = effect or data.get("effect")
    if data.get("image"):
        payload["media_url"] = str(data["image"])
    if data.get("clickAction") or data.get("url"):
        payload["url"] = str(data.get("clickAction") or data.get("url"))
    if data.get("color"):
        payload["accent_hex"] = str(data["color"])
    if data.get("timeout") is not None:
        payload["duration_s"] = max(2, min(int(data["timeout"]), 120))
    if data.get("group"):
        payload["thread_id"] = str(data["group"])
    if data.get("channel"):
        payload["channel"] = str(data["channel"])
    if data.get("target_surfaces"):
        payload["target_surfaces"] = list(data["target_surfaces"])
    if data.get("tts_text"):
        payload["tts_text"] = str(data["tts_text"])
    if isinstance(data.get("escalation"), dict):
        payload["escalation"] = dict(data["escalation"])

    # Android 18 Beta 1 / HA Companion extras
    android: dict[str, Any] = {}
    for k_in, k_out in (
        ("channel", "channel_id"),
        ("group", "group_key"),
        ("sticky", "sticky"),
        ("persistent", "persistent"),
        ("chronometer", "chronometer_countdown"),
        ("when", "chronometer_ms"),
        ("progress", "progress"),
        ("progress_max", "progress_max"),
        ("progress_indeterminate", "progress_indeterminate"),
        ("colorized", "colorized"),
    ):
        if data.get(k_in) is not None:
            android[k_out] = data[k_in]
    if isinstance(data.get("live_update"), dict):
        lu = data["live_update"]
        android["promoted_live_update"] = True
        android["style"] = "progress"
        if lu.get("short_text"):
            android["short_critical_text"] = str(lu["short_text"])[:7]
        if lu.get("segments"):
            android["progress_segments"] = lu["segments"]
        payload["live_card"] = {
            "progress": data.get("progress") or lu.get("progress"),
            "status_text": str(lu.get("short_text") or ""),
            "eta_text": str(lu.get("eta") or ""),
        }
    if android:
        payload["android"] = android
    return payload


class SmartHomeLauncherNotifyEntity(SmartHomeLauncherEntity, NotifyEntity):
    """Sends rich v2 notifications over smarthome_launcher/* WS & MQTT."""

    _attr_translation_key = "notify"

    def __init__(self, coordinator: Any) -> None:
        super().__init__(coordinator, "notify")

    async def async_send_message(
        self,
        message: str,
        title: str | None = None,
        *,
        data: dict[str, Any] | None = None,
    ) -> None:
        extra = data or {}
        payload = build_notify_payload(
            message,
            title,
            topic=str(extra.get("topic") or "smarthome"),
            tag=extra.get("tag"),
            replace_tag=extra.get("replace_tag"),
            triage_tier=str(extra.get("triage_tier") or "normal"),
            expandable_details=extra.get("expandable_details"),
            copy_buttons=extra.get("copy_buttons"),
            actions=extra.get("actions"),
            feedback=extra.get("feedback"),
            effect=extra.get("effect"),
            extra=extra,
        )
        pending = self.hass.data.setdefault(DATA_PENDING_NOTIFICATIONS, {})
        pending[payload["id"]] = {
            str(action["id"])
            for action in payload.get("actions", ())
            if isinstance(action, dict) and action.get("id")
        }
        companion = getattr(getattr(self.coordinator, "hub", None), "companion", None)
        if companion is not None and _has_windows_remote(self.coordinator):
            try:
                await companion.send_notification(
                    str(title or "Home Assistant"), message
                )
                return
            except (CannotConnect, CommandTimeout) as err:
                _LOGGER.debug(
                    "Windows Toast delivery failed, falling back to WS: %s", err
                )
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "notify",
            payload,
        )
