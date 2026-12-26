"""Bi-directional ambient notification inbox, live appliances, and adaptive 1-to-2 spotlight."""

from __future__ import annotations

import logging
import time
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .ambient_spotlight import (
    COMMUTE_HOURS,
    MAX_STATUS_PILLS,
    build_spotlight_stage,
    collect_running_appliances,
)
from .const import DOMAIN

__all__ = [
    "COMMUTE_HOURS",
    "MAX_STATUS_PILLS",
    "AmbientActionView",
    "build_spotlight_stage",
    "collect_running_appliances",
    "dismiss_ambient_notice",
    "get_active_notices",
    "record_ambient_notice",
    "register_ambient_notify_listener",
    "snooze_ambient_topic",
]

_LOGGER = logging.getLogger(__name__)
DATA_AMBIENT_INBOX = f"{DOMAIN}_ambient_inbox"
DATA_AMBIENT_SNOOZES = f"{DOMAIN}_ambient_snoozes"
MAX_INBOX_ITEMS = 40
_URGENT_TIERS = frozenset({"urgent", "critical"})
_MESSAGING_TOPICS = frozenset({"comms", "messaging", "chat"})


def _get_inbox(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    store = hass.data.get(DATA_AMBIENT_INBOX)
    if not isinstance(store, dict):
        store = {}
        hass.data[DATA_AMBIENT_INBOX] = store
    return store


def _get_snoozes(hass: HomeAssistant) -> dict[str, float]:
    store = hass.data.get(DATA_AMBIENT_SNOOZES)
    if not isinstance(store, dict):
        store = {}
        hass.data[DATA_AMBIENT_SNOOZES] = store
    return store


def record_ambient_notice(
    hass: HomeAssistant, payload: dict[str, Any]
) -> dict[str, Any]:
    """Store or coalesce a notification envelope in the HA ambient inbox."""
    inbox = _get_inbox(hass)
    now_ms = int(time.time() * 1000)
    nid = str(
        payload.get("replace_tag")
        or payload.get("tag")
        or payload.get("id")
        or f"ha_{now_ms}"
    ).strip()
    topic = str(payload.get("topic") or "smarthome").strip().lower()
    tier = str(payload.get("triage_tier") or "normal").strip().lower()
    camera_eid = str(payload.get("camera_entity_id") or "").strip()
    snapshot_url = str(payload.get("snapshot_url") or "").strip()
    if camera_eid and not snapshot_url:
        snapshot_url = f"/api/camera_proxy/{camera_eid}"

    prev = inbox.get(nid)
    occ = int(
        payload.get("occurrence_count")
        or (
            int(prev.get("occurrence_count", 1)) + 1
            if prev and not payload.get("replace_tag")
            else 1
        )
    )
    record: dict[str, Any] = {
        "id": nid,
        "replace_tag": str(payload.get("replace_tag") or "").strip(),
        "topic": topic,
        "triage_tier": tier,
        "badge": str(payload.get("badge") or topic.upper()).strip(),
        "title": str(payload.get("title") or "").strip(),
        "message": str(payload.get("message") or "").strip(),
        "occurrence_count": max(1, occ),
        "accent_hex": str(
            payload.get("accent_hex")
            or ("#EF4444" if tier == "critical" else "#38BDF8")
        ),
        "camera_entity_id": camera_eid,
        "snapshot_url": snapshot_url,
        "media_url": str(payload.get("media_url") or "").strip(),
        "privacy_redacted_summary": str(
            payload.get("privacy_redacted_summary") or ""
        ).strip(),
        "live_card": payload.get("live_card"),
        "url": str(payload.get("url") or "").strip(),
        "timestamp_ms": int(payload.get("timestamp_ms") or now_ms),
        "expires_at_ms": int(payload.get("expires_at_ms") or 0),
    }
    inbox[nid] = record
    if len(inbox) > MAX_INBOX_ITEMS:
        oldest = sorted(
            inbox.items(), key=lambda kv: int(kv[1].get("timestamp_ms") or 0)
        )[0][0]
        inbox.pop(oldest, None)
    return record


def dismiss_ambient_notice(
    hass: HomeAssistant,
    notice_id: str,
    *,
    device_id: str | None = None,
    broadcast: bool = True,
) -> bool:
    """Dismiss a notice from HA inbox and optionally broadcast to connected devices."""
    clean = notice_id.strip()
    if not clean:
        return False
    inbox = _get_inbox(hass)
    removed = inbox.pop(clean, None) is not None
    if not removed:
        for key, item in list(inbox.items()):
            if item.get("id") == clean or item.get("replace_tag") == clean:
                inbox.pop(key, None)
                removed = True
    if broadcast and device_id:
        from .ws_api import async_send_device_command

        async_send_device_command(hass, device_id, "dismiss_notice", {"id": clean})
    return removed


def snooze_ambient_topic(
    hass: HomeAssistant,
    topic: str,
    duration_s: int = 7200,
    *,
    device_id: str | None = None,
    broadcast: bool = True,
) -> dict[str, Any]:
    """Snooze a non-critical topic and purge matching normal/ambient notices."""
    clean_topic = topic.strip().lower() or "smarthome"
    until = time.time() + max(60, int(duration_s))
    _get_snoozes(hass)[clean_topic] = until
    inbox = _get_inbox(hass)
    for key, item in list(inbox.items()):
        if (
            item.get("topic") == clean_topic
            and item.get("triage_tier") not in _URGENT_TIERS
        ):
            inbox.pop(key, None)
    if broadcast and device_id:
        from .ws_api import async_send_device_command

        async_send_device_command(
            hass,
            device_id,
            "snooze_topic",
            {"topic": clean_topic, "duration_s": int(duration_s)},
        )
    return {"topic": clean_topic, "until": until}


def get_active_notices(
    hass: HomeAssistant, *, living_room_privacy: bool = True
) -> list[dict[str, Any]]:
    """Return unexpired, unsnoozed active notices with optional living-room chat redaction."""
    inbox = _get_inbox(hass)
    snoozes = _get_snoozes(hass)
    now_s = time.time()
    now_ms = int(now_s * 1000)
    out: list[dict[str, Any]] = []
    for key, raw in list(inbox.items()):
        exp = int(raw.get("expires_at_ms") or 0)
        if exp > 0 and exp <= now_ms:
            inbox.pop(key, None)
            continue
        tier = str(raw.get("triage_tier") or "normal").lower()
        topic = str(raw.get("topic") or "smarthome").lower()
        if tier not in _URGENT_TIERS and float(snoozes.get(topic) or 0.0) > now_s:
            continue
        item = dict(raw)
        if living_room_privacy and topic in _MESSAGING_TOPICS:
            count = max(1, int(item.get("occurrence_count") or 1))
            item["message"] = item.get("privacy_redacted_summary") or (
                "1 new message" if count == 1 else f"{count} new messages"
            )
            item["redacted"] = True
        out.append(item)
    out.sort(
        key=lambda it: (
            it.get("triage_tier") in _URGENT_TIERS,
            int(it.get("timestamp_ms") or 0),
        ),
        reverse=True,
    )
    return out


class AmbientActionView(HomeAssistantView):
    """POST /api/smarthome_launcher/ambient_action for bi-directional dismiss/snooze sync."""

    url = f"/api/{DOMAIN}/ambient_action"
    name = f"api:{DOMAIN}:ambient_action"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        try:
            body = await request.json()
        except ValueError:
            return self.json({"ok": False, "error": "invalid_json"}, status_code=400)
        action = str(body.get("action") or "").strip().lower()
        device_id = str(body.get("device_id") or "").strip() or None
        if action == "dismiss":
            nid = str(body.get("id") or body.get("notice_id") or "").strip()
            ok = dismiss_ambient_notice(
                hass,
                nid,
                device_id=device_id,
                broadcast=bool(body.get("broadcast", True)),
            )
            return self.json({"ok": True, "dismissed": ok, "id": nid})
        if action == "snooze":
            topic = str(body.get("topic") or "smarthome").strip()
            dur = int(body.get("duration_s") or 7200)
            res = snooze_ambient_topic(
                hass,
                topic,
                dur,
                device_id=device_id,
                broadcast=bool(body.get("broadcast", True)),
            )
            return self.json({"ok": True, **res})
        if action == "upsert":
            rec = record_ambient_notice(hass, dict(body.get("notice") or body))
            return self.json({"ok": True, "notice": rec})
        return self.json({"ok": False, "error": "unknown_action"}, status_code=400)


def register_ambient_notify_listener(hass: HomeAssistant) -> None:
    """Attach a call_service listener to mirror HA notify & persistent notifications into inbox."""
    bus = getattr(hass, "bus", None)
    if bus is None or not hasattr(bus, "async_listen"):
        return

    def _on_notify_call(event: Any) -> None:
        data = getattr(event, "data", None) or {}
        domain = str(data.get("domain") or "").lower()
        service = str(data.get("service") or "").lower()
        sdata = data.get("service_data")
        if not isinstance(sdata, dict):
            return
        if domain == "notify" and (service.startswith(DOMAIN) or service == "notify"):
            extra = sdata.get("data") if isinstance(sdata.get("data"), dict) else {}
            record_ambient_notice(
                hass,
                {
                    **extra,
                    "title": sdata.get("title") or extra.get("title") or "",
                    "message": sdata.get("message") or "",
                },
            )
        elif domain == "persistent_notification" and service == "create":
            record_ambient_notice(
                hass,
                {
                    "id": sdata.get("notification_id") or "",
                    "topic": "smarthome",
                    "title": sdata.get("title") or "Home Assistant",
                    "message": sdata.get("message") or "",
                },
            )
        elif domain == "persistent_notification" and service == "dismiss":
            dismiss_ambient_notice(
                hass, str(sdata.get("notification_id") or ""), broadcast=False
            )

    bus.async_listen("call_service", _on_notify_call)
