"""Live appliance collector and adaptive 1-to-2 spotlight projection for HA ambient card."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

MAX_STATUS_PILLS = 3
COMMUTE_HOURS = frozenset({6, 7, 8, 9, 16, 17, 18, 19})
_URGENT_TIERS = frozenset({"urgent", "critical"})
_PINNABLE_KINDS = frozenset(
    {"camera_alert", "live_appliance", "weather_warning", "fleet_critical"}
)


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
        elif any(
            k in eid
            for k in (
                "washing_machine",
                "dishwasher",
                "dryer",
                "airfryer",
                "rice_cooker",
            )
        ):
            if state in (
                "unknown",
                "unavailable",
                "off",
                "idle",
                "stop",
                "0",
                "0.0",
                "none",
                "",
            ):
                continue
            name = str(
                st.attributes.get("friendly_name")
                or eid.split(".", 1)[-1].replace("_", " ").title()
            )
            pct_raw = st.attributes.get("progress") or st.attributes.get(
                "progress_percent"
            )
            pct = int(float(pct_raw)) if isinstance(pct_raw, (int, float)) else None
            urgent = state in ("done", "finished", "fertig", "error", "alert")
            cards.append(
                {
                    "id": eid,
                    "name": name,
                    "state_label": state.title(),
                    "progress_percent": max(0, min(100, pct))
                    if pct is not None
                    else None,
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
            kind = (
                "camera_alert"
                if (n.get("camera_entity_id") or n.get("snapshot_url"))
                else "notification"
            )
            items.append(
                {
                    "id": str(n.get("id") or "notice"),
                    "kind": kind,
                    "triage_tier": tier,
                    "badge": str(n.get("badge") or "NOTICE"),
                    "icon": (
                        "📷"
                        if kind == "camera_alert"
                        else ("⚠️" if tier in _URGENT_TIERS else "🔔")
                    ),
                    "title": str(n.get("title") or n.get("message") or ""),
                    "subtitle": str(n.get("message") or "") if n.get("title") else "",
                    "accent_hex": str(n.get("accent_hex") or "#38BDF8"),
                    "image_url": str(n.get("snapshot_url") or n.get("media_url") or ""),
                    "camera_entity_id": str(n.get("camera_entity_id") or ""),
                    "live_card": n.get("live_card"),
                    "qr_url": str(n.get("url") or ""),
                    "created_at_ms": int(n.get("timestamp_ms") or now_ms),
                    "dwell_multiplier": (
                        2.0
                        if (tier in _URGENT_TIERS or kind in _PINNABLE_KINDS)
                        else 1.0
                    ),
                }
            )
    if settings.get("show_appliances", True):
        for a in appliances:
            urgent = bool(a.get("urgent", False))
            pct = a.get("progress_percent")
            eta = str(a.get("eta_label") or "")
            sub = " · ".join(
                p
                for p in (
                    str(a.get("state_label") or ""),
                    f"{pct}%" if pct is not None else "",
                    eta,
                )
                if p
            )
            items.append(
                {
                    "id": f"app_{a['id']}",
                    "kind": "live_appliance",
                    "triage_tier": "urgent" if urgent else "normal",
                    "badge": "TIMER DONE" if urgent else "LIVE TIMER",
                    "icon": str(a.get("icon") or "⏱️"),
                    "title": str(a.get("name") or "Appliance"),
                    "subtitle": sub,
                    "accent_hex": str(a.get("accent_hex") or "#F59E0B"),
                    "live_card": {
                        "progress": pct,
                        "eta_text": eta,
                        "status_text": str(a.get("state_label") or ""),
                    },
                    "created_at_ms": now_ms,
                    "dwell_multiplier": 2.0,
                }
            )
    for idx, ins in enumerate(insights):
        cat = str(ins.get("category") or "INSIGHT").upper()
        kind = (
            "weather_warning"
            if ("WARN" in cat or "WETTER" in cat)
            else (
                "commute"
                if ("COMMUTE" in cat or "TRANSIT" in cat)
                else (
                    "calendar"
                    if "CALENDAR" in cat
                    else ("news" if "NEWS" in cat else "ai_briefing")
                )
            )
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
                "dwell_multiplier": (
                    2.0 if (tier in _URGENT_TIERS or kind in _PINNABLE_KINDS) else 1.0
                ),
            }
        )

    def _score(it: dict[str, Any]) -> float:
        t = it["triage_tier"]
        k = it["kind"]
        s = (
            100.0
            if t == "critical"
            else (85.0 if t == "urgent" else (55.0 if t == "normal" else 35.0))
        )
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
    pinned = next(
        (
            it
            for it in items
            if it["triage_tier"] in _URGENT_TIERS or it["kind"] in _PINNABLE_KINDS
        ),
        None,
    )
    rotating = [it for it in items if pinned is None or it["id"] != pinned["id"]]
    pills = [p for p in kpis if p.strip()]
    if (
        settings.get("show_fleet_pill", True)
        and fleet_pill
        and fleet_pill.strip() not in pills
    ):
        pills.append(fleet_pill.strip())
    return {
        "primary_card": pinned or (rotating[0] if rotating else None),
        "secondary_card": rotating[0] if (pinned and rotating) else None,
        "items": items,
        "status_pills": pills[:MAX_STATUS_PILLS],
        "has_pinned_alert": pinned is not None,
    }
