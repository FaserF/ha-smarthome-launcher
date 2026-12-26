"""Bi-directional ambient notification inbox, live appliances, and adaptive 1-to-2 spotlight."""

from __future__ import annotations

import logging
import time
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
DATA_AMBIENT_INBOX = f"{DOMAIN}_ambient_inbox"
DATA_AMBIENT_SNOOZES = f"{DOMAIN}_ambient_snoozes"
MAX_INBOX_ITEMS = 40
MAX_STATUS_PILLS = 3
COMMUTE_HOURS = frozenset({6, 7, 8, 9, 16, 17, 18, 19})
_URGENT_TIERS = frozenset({"urgent", "critical"})
_PINNABLE_KINDS = frozenset({"camera_alert", "live_appliance", "weather_warning", "fleet_critical"})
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


def record_ambient_notice(hass: HomeAssistant, payload: dict[str, Any]) -> dict[str, Any]:
    """Store or coalesce a notification envelope in the HA ambient inbox."""
    inbox = _get_inbox(hass)
    now_ms = int(time.time() * 1000)
    nid = str(payload.get("replace_tag") or payload.get("tag") or payload.get("id") or f"ha_{now_ms}").strip()
    topic = str(payload.get("topic") or "smarthome").strip().lower()
    tier = str(payload.get("triage_tier") or "normal").strip().lower()
    camera_eid = str(payload.get("camera_entity_id") or "").strip()
    snapshot_url = str(payload.get("snapshot_url") or "").strip()
    if camera_eid and not snapshot_url:
        snapshot_url = f"/api/camera_proxy/{camera_eid}"

    prev = inbox.get(nid)
    occ = int(payload.get("occurrence_count") or (int(prev.get("occurrence_count", 1)) + 1 if prev and not payload.get("replace_tag") else 1))
    record: dict[str, Any] = {
        "id": nid,
        "replace_tag": str(payload.get("replace_tag") or "").strip(),
        "topic": topic,
        "triage_tier": tier,
        "badge": str(payload.get("badge") or topic.upper()).strip(),
        "title": str(payload.get("title") or "").strip(),
        "message": str(payload.get("message") or "").strip(),
        "occurrence_count": max(1, occ),
        "accent_hex": str(payload.get("accent_hex") or ("#EF4444" if tier == "critical" else "#38BDF8")),
        "camera_entity_id": camera_eid,
        "snapshot_url": snapshot_url,
        "media_url": str(payload.get("media_url") or "").strip(),
        "privacy_redacted_summary": str(payload.get("privacy_redacted_summary") or "").strip(),
        "live_card": payload.get("live_card"),
        "url": str(payload.get("url") or "").strip(),
        "timestamp_ms": int(payload.get("timestamp_ms") or now_ms),
        "expires_at_ms": int(payload.get("expires_at_ms") or 0),
    }
    inbox[nid] = record
    if len(inbox) > MAX_INBOX_ITEMS:
        oldest = sorted(inbox.items(), key=lambda kv: int(kv[1].get("timestamp_ms") or 0))[0][0]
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
        if item.get("topic") == clean_topic and item.get("triage_tier") not in _URGENT_TIERS:
            inbox.pop(key, None)
    if broadcast and device_id:
        from .ws_api import async_send_device_command

        async_send_device_command(hass, device_id, "snooze_topic", {"topic": clean_topic, "duration_s": int(duration_s)})
    return {"topic": clean_topic, "until": until}


def get_active_notices(hass: HomeAssistant, *, living_room_privacy: bool = True) -> list[dict[str, Any]]:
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
    out.sort(key=lambda it: (it.get("triage_tier") in _URGENT_TIERS, int(it.get("timestamp_ms") or 0)), reverse=True)
    return out


def collect_running_appliances(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Collect active HA timer.* entities and kitchen/laundry appliance states."""
    now = dt_util.utcnow()
    cards: list[dict[str, Any]] = []
    for st in hass.states.async_all():
        eid = st.entity_id
        state = str(st.state or "").strip().lower()
        if eid.startswith("timer.") and state == "active":
            name = str(st.attributes.get("friendly_name") or eid.replace("timer.", ""))
            finishes_raw = st.attributes.get("finishes_at")
            rem_min: int | None = None
            eta_label = "Active"
            if isinstance(finishes_raw, str) and finishes_raw:
                dt_end = dt_util.parse_datetime(finishes_raw)
                if dt_end is not None:
                    rem_s = max(0, int((dt_util.as_utc(dt_end) - now).total_seconds()))
                    rem_min = max(0, rem_s // 60)
                    eta_label = f"{rem_min}m" if rem_min > 0 else f"{rem_s}s"
            cards.append(
                {
                    "id": eid,
                    "name": name,
                    "state_label": "Running",
                    "eta_minutes": rem_min,
                    "eta_label": eta_label,
                    "icon": "⏱️",
                    "accent_hex": "#38BDF8",
                    "urgent": rem_min is not None and rem_min <= 1,
                }
            )
        elif any(k in eid for k in ("washing_machine", "dishwasher", "dryer", "airfryer", "rice_cooker")):
            if state in ("unknown", "unavailable", "off", "idle", "stop", "0", "0.0", "none", ""):
                continue
            name = str(st.attributes.get("friendly_name") or eid.split(".", 1)[-1].replace("_", " ").title())
            pct_raw = st.attributes.get("progress") or st.attributes.get("progress_percent")
            pct = int(float(pct_raw)) if isinstance(pct_raw, (int, float)) else None
            urgent = state in ("done", "finished", "fertig", "error", "alert")
            cards.append(
                {
                    "id": eid,
                    "name": name,
                    "state_label": state.title(),
                    "progress_percent": max(0, min(100, pct)) if pct is not None else None,
                    "eta_label": str(st.attributes.get("eta") or ""),
                    "icon": "🧺" if ("wash" in eid or "dry" in eid) else "🍳",
                    "accent_hex": "#EF4444" if urgent else "#F59E0B",
                    "urgent": urgent,
                }
            )
    return cards[:6]


def build_spotlight_stage(
    *,
    notices: list[dict[str, Any]],
    appliances: list[dict[str, Any]],
    insights: list[dict[str, Any]],
    kpis: list[str],
    settings: dict[str, Any],
    local_hour: int,
    fleet_pill: str | None = None,
) -> dict[str, Any]:
    """Project HA snapshot data into an adaptive 1-to-2 spotlight card stage + max 3 pills."""
    now_ms = int(time.time() * 1000)
    items: list[dict[str, Any]] = []
    if settings.get("show_notifications", True):
        for n in notices:
            tier = str(n.get("triage_tier") or "normal").lower()
            kind = "camera_alert" if (n.get("camera_entity_id") or n.get("snapshot_url")) else "notification"
            items.append(
                {
                    "id": str(n.get("id") or "notice"),
                    "kind": kind,
                    "triage_tier": tier,
                    "badge": str(n.get("badge") or "NOTICE"),
                    "icon": "📷" if kind == "camera_alert" else ("⚠️" if tier in _URGENT_TIERS else "🔔"),
                    "title": str(n.get("title") or n.get("message") or ""),
                    "subtitle": str(n.get("message") or "") if n.get("title") else "",
                    "accent_hex": str(n.get("accent_hex") or "#38BDF8"),
                    "image_url": str(n.get("snapshot_url") or n.get("media_url") or ""),
                    "camera_entity_id": str(n.get("camera_entity_id") or ""),
                    "live_card": n.get("live_card"),
                    "qr_url": str(n.get("url") or ""),
                    "created_at_ms": int(n.get("timestamp_ms") or now_ms),
                    "dwell_multiplier": 2.0 if (tier in _URGENT_TIERS or kind in _PINNABLE_KINDS) else 1.0,
                }
            )
    if settings.get("show_appliances", True):
        for a in appliances:
            urgent = bool(a.get("urgent", False))
            pct = a.get("progress_percent")
            eta = str(a.get("eta_label") or "")
            items.append(
                {
                    "id": f"app_{a['id']}",
                    "kind": "live_appliance",
                    "triage_tier": "urgent" if urgent else "normal",
                    "badge": "TIMER DONE" if urgent else "LIVE TIMER",
                    "icon": str(a.get("icon") or "⏱️"),
                    "title": str(a.get("name") or "Appliance"),
                    "subtitle": " · ".join(p for p in (str(a.get("state_label") or ""), f"{pct}%" if pct is not None else "", eta) if p),
                    "accent_hex": str(a.get("accent_hex") or "#F59E0B"),
                    "live_card": {"progress": pct, "eta_text": eta, "status_text": str(a.get("state_label") or "")},
                    "created_at_ms": now_ms,
                    "dwell_multiplier": 2.0,
                }
            )
    for idx, ins in enumerate(insights):
        cat = str(ins.get("category") or "INSIGHT").upper()
        kind = (
            "weather_warning" if ("WARN" in cat or "WETTER" in cat)
            else ("commute" if ("COMMUTE" in cat or "TRANSIT" in cat)
            else ("calendar" if "CALENDAR" in cat
            else ("news" if "NEWS" in cat else "ai_briefing")))
        )
        if kind == "commute" and not settings.get("show_transit", True):
            continue
        if kind == "calendar" and not settings.get("show_calendar", True):
            continue
        if kind == "news" and not settings.get("show_news", True):
            continue
        if kind == "ai_briefing" and not settings.get("show_ai_briefing", True):
            continue
        tier = "urgent" if kind == "weather_warning" or "ALERT" in cat else "ambient"
        items.append(
            {
                "id": f"ins_{idx}_{kind}",
                "kind": kind,
                "triage_tier": tier,
                "badge": cat,
                "icon": str(ins.get("icon") or "✨"),
                "title": str(ins.get("title") or ""),
                "subtitle": str(ins.get("subtitle") or ""),
                "accent_hex": str(ins.get("accent_hex") or "#38BDF8"),
                "qr_url": str(ins.get("qr_url") or ""),
                "qr_caption": str(ins.get("qr_caption") or ""),
                "created_at_ms": now_ms,
                "dwell_multiplier": 2.0 if (tier in _URGENT_TIERS or kind in _PINNABLE_KINDS) else 1.0,
            }
        )

    def _score(it: dict[str, Any]) -> float:
        t = it["triage_tier"]
        k = it["kind"]
        s = 100.0 if t == "critical" else (85.0 if t == "urgent" else (55.0 if t == "normal" else 35.0))
        if k == "camera_alert":
            s += 40.0
        elif k == "weather_warning":
            s += 30.0
        elif k == "live_appliance":
            s += 28.0
        elif k == "commute" and local_hour in COMMUTE_HOURS:
            s += 25.0
        elif k == "calendar":
            s += 14.0
        return s

    items = [it for it in items if it.get("title")]
    items.sort(key=_score, reverse=True)
    pinned = next((it for it in items if it["triage_tier"] in _URGENT_TIERS or it["kind"] in _PINNABLE_KINDS), None)
    rotating = [it for it in items if pinned is None or it["id"] != pinned["id"]]
    pills = [p for p in kpis if p.strip()]
    if settings.get("show_fleet_pill", True) and fleet_pill and fleet_pill.strip() not in pills:
        pills.append(fleet_pill.strip())
    return {
        "primary_card": pinned or (rotating[0] if rotating else None),
        "secondary_card": rotating[0] if (pinned and rotating) else None,
        "items": items,
        "status_pills": pills[:MAX_STATUS_PILLS],
        "has_pinned_alert": pinned is not None,
    }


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
            ok = dismiss_ambient_notice(hass, nid, device_id=device_id, broadcast=bool(body.get("broadcast", True)))
            return self.json({"ok": True, "dismissed": ok, "id": nid})
        if action == "snooze":
            topic = str(body.get("topic") or "smarthome").strip()
            dur = int(body.get("duration_s") or 7200)
            res = snooze_ambient_topic(hass, topic, dur, device_id=device_id, broadcast=bool(body.get("broadcast", True)))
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
            record_ambient_notice(hass, {**extra, "title": sdata.get("title") or extra.get("title") or "", "message": sdata.get("message") or ""})
        elif domain == "persistent_notification" and service == "create":
            record_ambient_notice(hass, {"id": sdata.get("notification_id") or "", "topic": "smarthome", "title": sdata.get("title") or "Home Assistant", "message": sdata.get("message") or ""})
        elif domain == "persistent_notification" and service == "dismiss":
            dismiss_ambient_notice(hass, str(sdata.get("notification_id") or ""), broadcast=False)

    bus.async_listen("call_service", _on_notify_call)
