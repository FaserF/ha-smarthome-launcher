"""Rich floating overlay Notify entity for Smart Home Launcher (Bot API 9.x parity)."""

from __future__ import annotations

import uuid
from typing import Any

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .briefing import CANONICAL_TOPICS, TOPIC_BADGES, _normalize_du_form
from .const import (
    DATA_PENDING_NOTIFICATIONS,
    MAX_NOTIFICATION_MSG_LEN,
    MAX_NOTIFICATION_TITLE_LEN,
)
from .entity import SmartHomeLauncherEntity
from .ws_api import async_send_device_command

TRIAGE_TIERS: tuple[str, ...] = ("urgent", "normal", "digest")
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
    actions: list[dict[str, str]] | None = None,
    feedback: bool | None = None,
    effect: str | None = None,
    notice_id: str | None = None,
) -> dict[str, Any]:
    """Build a canonical Du-Form HTML notification payload for the launcher WS bridge."""
    resolved_topic = topic if topic in CANONICAL_TOPICS else "assistant"
    resolved_tier = triage_tier if triage_tier in TRIAGE_TIERS else "normal"
    effective_tag = (replace_tag or tag or "").strip() or None
    nid = notice_id or effective_tag or uuid.uuid4().hex[:16]
    clean_title = _normalize_du_form((title or "")[:MAX_NOTIFICATION_TITLE_LEN])
    clean_msg = _normalize_du_form(message[:MAX_NOTIFICATION_MSG_LEN])

    include_fb = (resolved_tier == "normal") if feedback is None else bool(feedback)
    final_actions = list(actions or [])
    if include_fb and not final_actions:
        final_actions = [dict(a) for a in DEFAULT_FEEDBACK_ACTIONS]

    payload: dict[str, Any] = {
        "id": nid,
        "title": clean_title,
        "message": clean_msg,
        "parse_mode": "HTML",
        "topic": resolved_topic,
        "badge": TOPIC_BADGES.get(resolved_topic, "✨ Assistenz"),
        "triage_tier": resolved_tier,
        "feedback": include_fb,
    }
    if effective_tag:
        payload["tag"] = effective_tag
    if replace_tag:
        payload["replace_tag"] = replace_tag.strip()
    if expandable_details:
        payload["expandable_details"] = _normalize_du_form(expandable_details[:2000])
    if copy_buttons:
        payload["copy_buttons"] = copy_buttons
    if final_actions:
        payload["actions"] = final_actions
    if effect:
        payload["effect"] = effect
    return payload


class SmartHomeLauncherNotifyEntity(SmartHomeLauncherEntity, NotifyEntity):
    """Sends rich Du-Form HTML overlay notifications over smarthome_launcher/* WS."""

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
        )
        pending = self.hass.data.setdefault(DATA_PENDING_NOTIFICATIONS, {})
        pending[payload["id"]] = {
            str(action["id"])
            for action in payload.get("actions", ())
            if isinstance(action, dict) and action.get("id")
        }
        async_send_device_command(
            self.hass,
            self.coordinator.data.device_id,
            "notify",
            payload,
        )
