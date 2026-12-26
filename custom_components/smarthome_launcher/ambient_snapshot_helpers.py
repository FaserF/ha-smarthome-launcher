"""Helper resolvers for the SSoT Ambient Snapshot API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

from .const import SCREENSAVER_SCENARIOS

PAUSED_GRACE_SECONDS = 300
_VALID_SCENARIOS = frozenset(s for s in SCREENSAVER_SCENARIOS if s != "auto")
_UNAVAILABLE = frozenset({"unknown", "unavailable", ""})


def dedupe_entities(items: list[Any]) -> list[str]:
    """Deduplicate entity IDs preserving priority order."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        if not isinstance(raw, str):
            continue
        eid = raw.strip()
        if eid and eid not in seen:
            seen.add(eid)
            out.append(eid)
    return out


def parse_dt(value: Any) -> datetime | None:
    """Parse a datetime or ISO string to UTC datetime."""
    if isinstance(value, datetime):
        return dt_util.as_utc(value)
    if isinstance(value, str) and value.strip():
        parsed = dt_util.parse_datetime(value.strip())
        if parsed is not None:
            return dt_util.as_utc(parsed)
    return None


def read_state_value(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """Read a valid HA entity state or None when unavailable."""
    if not entity_id:
        return None
    st = hass.states.get(entity_id)
    if st is None or st.state in _UNAVAILABLE:
        return None
    return st.state


def is_within_paused_grace(st: State, now: datetime) -> bool:
    """Return True if a paused media_player is within the 5-minute grace window."""
    attrs = st.attributes
    ts = (
        parse_dt(attrs.get("paused_at"))
        or parse_dt(attrs.get("media_position_updated_at"))
        or parse_dt(getattr(st, "last_changed", None))
        or parse_dt(getattr(st, "last_updated", None))
    )
    if ts is None:
        return True
    return (now - ts).total_seconds() <= PAUSED_GRACE_SECONDS


def format_media_state(st: State, now: datetime) -> dict[str, Any]:
    """Format a HA media_player State into the Ambient Snapshot media schema."""
    attrs = st.attributes
    title = str(attrs.get("media_title") or attrs.get("friendly_name") or st.entity_id)
    artist = str(attrs.get("media_artist") or "").strip()
    series = str(
        attrs.get("media_series_title") or attrs.get("series_title") or ""
    ).strip()
    album = str(attrs.get("media_album_name") or "").strip()
    source = str(
        attrs.get("app_name")
        or attrs.get("source")
        or attrs.get("friendly_name")
        or st.entity_id.replace("media_player.", "")
    )
    sub_parts = [p for p in (series, artist, album) if p]
    subtitle = " • ".join(sub_parts) if sub_parts else source
    dur_raw = attrs.get("media_duration")
    pos_raw = attrs.get("media_position")
    duration_sec = (
        max(0, int(dur_raw))
        if isinstance(dur_raw, (int, float)) and not isinstance(dur_raw, bool)
        else 0
    )
    position_sec = (
        max(0, int(pos_raw))
        if isinstance(pos_raw, (int, float)) and not isinstance(pos_raw, bool)
        else 0
    )
    if st.state == "playing" and position_sec >= 0:
        updated_at = parse_dt(attrs.get("media_position_updated_at"))
        if updated_at is not None:
            position_sec += max(0, int((now - updated_at).total_seconds()))
            if duration_sec > 0:
                position_sec = min(duration_sec, position_sec)
    progress_pct = (
        round(min(100.0, max(0.0, (position_sec / duration_sec) * 100.0)), 1)
        if duration_sec > 0
        else 0.0
    )
    picture = attrs.get("entity_picture") or attrs.get("entity_picture_local")
    picture_str = (
        str(picture).strip() if isinstance(picture, str) and picture.strip() else None
    )
    backdrop_raw = attrs.get("entity_picture_local") or picture_str
    backdrop_str = (
        str(backdrop_raw).strip()
        if isinstance(backdrop_raw, str) and backdrop_raw.strip()
        else picture_str
    )
    return {
        "entity_id": st.entity_id,
        "title": title,
        "artist": artist,
        "subtitle": subtitle,
        "source": source,
        "state": st.state,
        "picture": picture_str,
        "backdrop": backdrop_str,
        "progress_pct": progress_pct,
        "position_sec": position_sec,
        "duration_sec": duration_sec,
    }


def resolve_active_media(
    hass: HomeAssistant, entity_ids: list[str], now: datetime
) -> dict[str, Any] | None:
    """Resolve active media (playing prioritized, paused within 5m grace)."""
    paused_candidate: State | None = None
    for eid in entity_ids:
        st = hass.states.get(eid)
        if st is None:
            continue
        if st.state == "playing":
            return format_media_state(st, now)
        if st.state == "paused" and paused_candidate is None:
            if is_within_paused_grace(st, now):
                paused_candidate = st
    if paused_candidate is not None:
        return format_media_state(paused_candidate, now)
    return None


def resolve_warning(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """Resolve active weather warning text or None."""
    if not entity_id:
        return None
    st = hass.states.get(entity_id)
    if st is None or st.state in _UNAVAILABLE:
        return None
    for key in ("warning_1_name", "warning_1_headline"):
        val = st.attributes.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    raw = st.state.strip()
    if raw.lower() in ("0", "none", "off", "level 0"):
        return None
    if raw.isdigit():
        return f"Stufe {raw}" if int(raw) > 0 else None
    return raw


def resolve_weather(
    hass: HomeAssistant,
    weather_eid: str | None,
    rain_eid: str | None,
    warning: str | None,
    location_label: str | None,
) -> dict[str, Any]:
    """Resolve weather block for the Ambient Snapshot."""
    st = hass.states.get(weather_eid) if weather_eid else None
    condition = st.state if st and st.state not in _UNAVAILABLE else None
    temp = st.attributes.get("temperature") if st else None
    unit = str(st.attributes.get("temperature_unit") or "°C") if st else "°C"
    location = location_label or (
        str(st.attributes.get("friendly_name"))
        if st and st.attributes.get("friendly_name")
        else ""
    )
    formatted = f"{temp}{unit}" if temp is not None else (condition or "—")
    rain_val = read_state_value(hass, rain_eid)
    rain_st = hass.states.get(rain_eid) if rain_eid else None
    rain_unit = (
        str(rain_st.attributes.get("unit_of_measurement") or "%") if rain_st else "%"
    )
    sub_parts = [
        p
        for p in (
            condition,
            location,
            f"💧 {rain_val}{rain_unit}" if rain_val else "",
        )
        if p
    ]
    return {
        "formatted": formatted,
        "subtitle": " · ".join(sub_parts),
        "condition": condition,
        "location": location,
        "hourly_forecast": [],
        "warning": warning,
    }


def _parse_int_minutes(raw: Any) -> int | None:
    """Parse an integer minute value from numeric or string state/attribute."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return int(round(float(raw)))
    text = str(raw).strip().replace(",", ".")
    if not text:
        return None
    try:
        return int(round(float(text)))
    except ValueError:
        return None


def _extract_delay_minutes(
    hass: HomeAssistant,
    commute_eid: str | None,
    delay_minutes_eid: str | None,
    departures_eid: str | None,
) -> int:
    """Extract numeric delay in minutes from dedicated sensor or departures attrs."""
    if delay_minutes_eid:
        parsed = _parse_int_minutes(read_state_value(hass, delay_minutes_eid))
        if parsed is not None:
            return max(0, parsed)
    for eid in (commute_eid, departures_eid):
        if not eid:
            continue
        st = hass.states.get(eid)
        if st is None:
            continue
        attrs = st.attributes
        for key in ("delay_minutes", "delayDeparture", "delay"):
            parsed = _parse_int_minutes(attrs.get(key))
            if parsed is not None:
                return max(0, parsed)
        deps = attrs.get("next_departures")
        if isinstance(deps, list) and deps and isinstance(deps[0], dict):
            first = deps[0]
            for key in ("delay", "delayDeparture", "dep_delay"):
                parsed = _parse_int_minutes(first.get(key))
                if parsed is not None:
                    return max(0, parsed)
    return 0


def resolve_commute(
    hass: HomeAssistant,
    commute_eid: str | None,
    delay_eid: str | None,
    cancel_eid: str | None,
    label: str | None,
    *,
    target_label: str | None = None,
    delay_minutes_eid: str | None = None,
    departures_eid: str | None = None,
    is_de: bool = False,
) -> dict[str, Any] | None:
    """Resolve commute status formatted as `→ <target>: X min (+Y)` (delay > 2m only)."""
    val = read_state_value(hass, commute_eid)
    delayed_flag = (read_state_value(hass, delay_eid) or "").lower() in (
        "on",
        "true",
        "yes",
    )
    cancelled = (read_state_value(hass, cancel_eid) or "").lower() in (
        "on",
        "true",
        "yes",
    )
    delay_minutes = _extract_delay_minutes(
        hass, commute_eid, delay_minutes_eid, departures_eid
    )
    delayed = delayed_flag or delay_minutes > 2
    if val is None and not delayed and not cancelled:
        return None
    st = hass.states.get(commute_eid) if commute_eid else None
    unit = str(st.attributes.get("unit_of_measurement") or "").strip() if st else ""
    target = (target_label or label or ("Pendeln" if is_de else "Commute")).strip()
    minutes = _parse_int_minutes(val)
    if minutes is not None:
        base = f"→ {target}: {minutes} min"
    elif val:
        base = f"→ {target}: {val}{f' {unit}' if unit else ''}".strip()
    else:
        base = f"→ {target}"
    if cancelled:
        formatted = f"{base} · {'Ausfall' if is_de else 'Cancelled'}"
    elif delay_minutes > 2:
        formatted = f"{base} (+{delay_minutes})"
    else:
        formatted = base
    return {
        "value": val or ("Cancelled" if cancelled else "Delayed"),
        "unit": unit,
        "formatted": formatted,
        "delayed": delayed,
        "cancelled": cancelled,
        "delay_minutes": delay_minutes,
    }


def resolve_energy(
    hass: HomeAssistant, power_eid: str | None, excluded_lights: list[str]
) -> dict[str, Any]:
    """Resolve live energy & active lights block for the Ambient Snapshot."""
    val = read_state_value(hass, power_eid)
    st = hass.states.get(power_eid) if power_eid else None
    unit = str(st.attributes.get("unit_of_measurement") or "W") if st else "W"
    watts: int | None = None
    if val is not None:
        try:
            watts = round(float(val))
        except ValueError:
            watts = None
    skip = {e.lower() for e in excluded_lights}
    active_lights: list[str] = []
    for light_st in hass.states.async_all("light"):
        eid = light_st.entity_id
        if light_st.state != "on" or eid.lower() in skip:
            continue
        if eid.endswith("_all") or "_segment_" in eid:
            continue
        active_lights.append(
            str(light_st.attributes.get("friendly_name") or eid.replace("light.", ""))
        )
    return {
        "value": val,
        "unit": unit,
        "watts": watts,
        "lights_count": len(active_lights),
        "active_lights": active_lights,
    }


def resolve_scenario(
    manual: str | None,
    has_media: bool,
    has_warning: bool,
    hour: int,
    watts: int | None,
) -> tuple[str, bool]:
    """Resolve active screensaver scenario and is_auto flag."""
    if manual and manual != "auto" and manual in _VALID_SCENARIOS:
        return manual, False
    if has_warning:
        return "ambient", True
    if has_media:
        return "media", True
    if hour >= 23 or hour < 6:
        return "night-clock", True
    if (watts or 0) >= 1800:
        return "energy", True
    if 6 <= hour < 10:
        return "morning", True
    return "ambient", True
