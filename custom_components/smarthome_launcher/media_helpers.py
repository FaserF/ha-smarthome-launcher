"""Helpers for media telemetry merging and structured play_media commands."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from homeassistant.components.media_player import MediaType
from homeassistant.util import dt as dt_util

from .models import MediaState

_FLAT_MEDIA_KEYS: tuple[tuple[str, str], ...] = (
    ("media_state", "state"),
    ("title", "title"),
    ("media_title", "title"),
    ("artist", "artist"),
    ("media_artist", "artist"),
    ("album", "album"),
    ("media_album_name", "album"),
    ("series_title", "series_title"),
    ("series", "series_title"),
    ("artwork_url", "artwork_url"),
    ("media_image_url", "artwork_url"),
    ("entity_picture", "artwork_url"),
    ("app_id", "app_id"),
    ("app_name", "app_name"),
    ("media_source", "media_source"),
    ("visual_mode", "visual_mode"),
    ("duration", "duration"),
    ("media_duration", "duration"),
    ("duration_ms", "duration_ms"),
    ("position", "position"),
    ("media_position", "position"),
    ("position_ms", "position_ms"),
    ("position_updated_at", "position_updated_at"),
    ("media_position_updated_at", "position_updated_at"),
)

_SCHEME_PROVIDER_MODE: dict[str, tuple[str, str]] = {
    "jellyfin": ("jellyfin", "cinema"),
    "plex": ("plex", "cinema"),
    "emby": ("emby", "cinema"),
    "cinema": ("cinema", "cinema"),
    "youtube": ("youtube", "video"),
    "smarttube": ("youtube", "video"),
    "spotify": ("spotify", "music"),
    "music": ("media_hub", "music"),
    "tunein": ("tunein", "radio"),
    "radiobrowser": ("radiobrowser", "radio"),
    "radio": ("radio", "radio"),
    "iptv": ("iptv", "live_tv"),
    "livetv": ("live_tv", "live_tv"),
    "live_tv": ("live_tv", "live_tv"),
    "channel": ("live_tv", "live_tv"),
}

_TYPE_MODE_MAP: dict[str, str] = {
    "movie": "cinema",
    "tvshow": "cinema",
    "episode": "cinema",
    "season": "cinema",
    "cinema": "cinema",
    "video": "video",
    "radio": "radio",
    "channel": "live_tv",
    "channels": "live_tv",
    "live_tv": "live_tv",
    "music": "music",
    "track": "music",
    "album": "music",
    "artist": "music",
    "playlist": "music",
}


def extract_flat_media(data: dict[str, Any]) -> dict[str, Any]:
    """Extract top-level flat media attributes into a normalized dict."""
    extracted: dict[str, Any] = {}
    for src, dst in _FLAT_MEDIA_KEYS:
        if src in data and dst not in extracted:
            extracted[dst] = data[src]
    return extracted


def _parse_seconds(
    payload: dict[str, Any], sec_key: str, alt_sec_key: str, ms_key: str
) -> tuple[int | None, bool]:
    for key, scale in ((sec_key, 1.0), (alt_sec_key, 1.0), (ms_key, 0.001)):
        if key in payload:
            raw = payload[key]
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                return max(0, int(raw * scale)), True
            return None, True
    return None, False


def _parse_timestamp(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        return dt_util.as_utc(raw) if raw.tzinfo is not None else raw
    if isinstance(raw, str) and raw.strip():
        parsed = dt_util.parse_datetime(raw.strip())
        if parsed is not None:
            return dt_util.as_utc(parsed) if parsed.tzinfo is not None else parsed
    return None


def merge_media_dict(media: MediaState, m: dict[str, Any]) -> None:
    """Merge a media/now_playing payload dictionary onto MediaState."""
    prev_state = (media.state or "").lower()
    for key in ("state", "title", "artist", "app_id", "app_name"):
        if key in m:
            setattr(media, key, m[key])
    if "album" in m or "media_album_name" in m:
        raw_album = m["album"] if "album" in m else m["media_album_name"]
        media.album = str(raw_album) if raw_album else None
    if "artwork_url" in m or "media_image_url" in m or "entity_picture" in m:
        raw_art = (
            m["artwork_url"]
            if "artwork_url" in m
            else m.get("media_image_url", m.get("entity_picture"))
        )
        media.artwork_url = str(raw_art) if raw_art else None
    if "series_title" in m or "series" in m:
        raw_series = m["series_title"] if "series_title" in m else m["series"]
        media.series_title = str(raw_series) if raw_series else None
    if "media_source" in m or "provider" in m:
        raw_src = m["media_source"] if "media_source" in m else m["provider"]
        media.media_source = str(raw_src).strip() if raw_src else None
    if "visual_mode" in m or "mode" in m:
        raw_vm = m["visual_mode"] if "visual_mode" in m else m["mode"]
        media.visual_mode = str(raw_vm).strip() if raw_vm else None
    if "app_id" not in m and "package" in m:
        media.app_id = m["package"]
    dur_val, has_dur = _parse_seconds(m, "duration", "media_duration", "duration_ms")
    if has_dur:
        media.duration = dur_val
    pos_val, has_pos = _parse_seconds(m, "position", "media_position", "position_ms")
    if has_pos:
        media.position = pos_val
    if "position_updated_at" in m or "media_position_updated_at" in m:
        raw_ts = (
            m["position_updated_at"]
            if "position_updated_at" in m
            else m["media_position_updated_at"]
        )
        media.position_updated_at = _parse_timestamp(raw_ts)
    elif has_pos:
        media.position_updated_at = (
            dt_util.utcnow() if media.position is not None else None
        )
    new_state = (media.state or "idle").lower()
    if new_state == "paused":
        if prev_state != "paused" or media.paused_at is None:
            media.paused_at = dt_util.utcnow()
    else:
        media.paused_at = None
    if isinstance(m.get("volume_level"), (int, float)) and not isinstance(
        m["volume_level"], bool
    ):
        media.volume_level = max(0.0, min(1.0, float(m["volume_level"])))
    if isinstance(m.get("is_volume_muted"), bool):
        media.is_volume_muted = m["is_volume_muted"]


def _infer_provider_and_mode(
    media_type: str, media_id: str, *, from_media_source: bool
) -> tuple[str, str]:
    low_id = media_id.strip().lower()
    low_type = media_type.strip().lower()
    provider = "media_hub" if from_media_source else ""
    mode = ""

    parsed = urlparse(low_id)
    scheme = parsed.scheme
    host = parsed.netloc
    if scheme in _SCHEME_PROVIDER_MODE:
        p_hint, m_hint = _SCHEME_PROVIDER_MODE[scheme]
        provider = provider or p_hint
        mode = m_hint
    elif scheme == "sml":
        seg = host or parsed.path.lstrip("/").split("/", 1)[0]
        provider = provider or "launcher"
        if seg in ("cinema", "continue_watching"):
            mode = "cinema"
        elif seg in ("youtube", "video"):
            mode = "video"
        elif seg == "radio":
            mode = "radio"
        elif seg in ("live_tv", "tv"):
            mode = "live_tv"
        elif seg in ("music", "library", "liked", "playlists"):
            mode = "music"
    elif "youtube.com" in host or "youtu.be" in host:
        provider = provider or "youtube"
        mode = "video"

    if not mode:
        if low_type in _TYPE_MODE_MAP:
            mode = _TYPE_MODE_MAP[low_type]
        elif low_type.startswith("audio/"):
            mode = "music"
        elif low_type.startswith("video/"):
            mode = "video"
        else:
            mode = "music" if from_media_source else "video"

    if not provider:
        provider = "launcher"
    return provider, mode


def build_play_media_payload(
    media_type: MediaType | str,
    media_id: str,
    *,
    kwargs: dict[str, Any],
    from_media_source: bool = False,
) -> dict[str, Any]:
    """Build structured play_media payload with provider and mode."""
    extra_raw = kwargs.get("extra")
    extra: dict[str, Any] = extra_raw if isinstance(extra_raw, dict) else {}
    raw_type = str(media_type)
    inferred_provider, inferred_mode = _infer_provider_and_mode(
        raw_type, media_id, from_media_source=from_media_source
    )
    provider_raw = kwargs.get("provider") or extra.get("provider")
    mode_raw = kwargs.get("mode") or extra.get("mode")
    provider = str(provider_raw).strip().lower() if provider_raw else inferred_provider
    mode = str(mode_raw).strip().lower() if mode_raw else inferred_mode

    payload: dict[str, Any] = {
        "media_type": raw_type,
        "media_id": media_id,
        "provider": provider,
        "mode": mode,
    }
    enqueue = kwargs.get("enqueue")
    if enqueue is not None:
        payload["enqueue"] = str(enqueue)
    return payload
