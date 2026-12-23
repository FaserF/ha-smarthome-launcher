"""Native Ambilight & Wallpaper light sync coordinator (zero shell scripts)."""

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_AMBILIGHT_ENABLED,
    CONF_AMBILIGHT_FALLBACK_LIGHT,
    CONF_AMBILIGHT_GUARD_ENTITIES,
    CONF_AMBILIGHT_LIGHTS,
    CONF_AMBILIGHT_MIN_INTERVAL,
    CONF_AMBILIGHT_SEGMENTS,
    DEFAULT_AMBILIGHT_MIN_INTERVAL,
    EVENT_WALLPAPER_SYNC,
)

_LOGGER = logging.getLogger(__name__)


def _clamp_rgb(rgb: Any) -> tuple[int, int, int] | None:
    if not isinstance(rgb, (list, tuple)) or len(rgb) != 3:
        return None
    try:
        r, g, b = (max(0, min(255, int(c))) for c in rgb)
        return (r, g, b)
    except (TypeError, ValueError):
        return None


class AmbilightSyncCoordinator:
    """Handles wallpaper/screen palette payloads natively inside Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        self._last_sync_at = 0.0
        self._saved_states: dict[str, dict[str, Any]] = {}
        self._active = False
        self.last_rgb: tuple[int, int, int] | None = None
        self.last_wallpaper_id: str | None = None

    @property
    def active(self) -> bool:
        """Return True if Ambilight sync is currently active."""
        return self._active

    def _guards_allow_sync(self) -> bool:
        """Check optional user-configured guard entities (e.g. darkness/override)."""
        guards = self._entry.options.get(CONF_AMBILIGHT_GUARD_ENTITIES) or []
        for entity_id in guards:
            state = self._hass.states.get(entity_id)
            if state is not None and state.state in ("on", "playing", "unavailable"):
                return False
        return True

    def _snapshot_lights(self, entity_ids: list[str]) -> None:
        for entity_id in entity_ids:
            if entity_id in self._saved_states:
                continue
            state = self._hass.states.get(entity_id)
            if state is not None:
                self._saved_states[entity_id] = {
                    "state": state.state,
                    "rgb_color": state.attributes.get("rgb_color"),
                    "brightness": state.attributes.get("brightness"),
                }

    async def async_restore_lights(self) -> None:
        """Restore saved light states when Ambilight/wallpaper sync stops."""
        if not self._saved_states:
            self._active = False
            return
        saved = dict(self._saved_states)
        self._saved_states.clear()
        self._active = False
        for entity_id, prev in saved.items():
            if prev["state"] == "off":
                await self._hass.services.async_call(
                    "light", "turn_off", {"entity_id": entity_id}, blocking=False
                )
            else:
                data: dict[str, Any] = {"entity_id": entity_id, "transition": 2}
                if prev.get("rgb_color"):
                    data["rgb_color"] = list(prev["rgb_color"])
                if prev.get("brightness") is not None:
                    data["brightness"] = prev["brightness"]
                await self._hass.services.async_call(
                    "light", "turn_on", data, blocking=False
                )

    async def async_handle_palette(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Process a wallpaper or Ambilight palette frame from a paired device."""
        active = bool(payload.get("active", True))
        wallpaper_id = str(payload.get("wallpaper_id") or "")
        avg_rgb = _clamp_rgb(payload.get("rgb") or payload.get("avg_rgb"))
        raw_segments = payload.get("segments") or []
        segments = [c for c in (_clamp_rgb(s) for s in raw_segments) if c is not None][
            :30
        ]

        self._hass.bus.async_fire(
            EVENT_WALLPAPER_SYNC,
            {
                "entry_id": self._entry.entry_id,
                "active": active,
                "wallpaper_id": wallpaper_id,
                "avg_rgb": list(avg_rgb) if avg_rgb else None,
                "segments": [list(s) for s in segments],
            },
        )

        if not active:
            await self.async_restore_lights()
            return {"ok": True, "mode": "restored"}

        if not self._entry.options.get(CONF_AMBILIGHT_ENABLED, False):
            return {"ok": True, "mode": "event_only"}

        min_interval = float(
            self._entry.options.get(
                CONF_AMBILIGHT_MIN_INTERVAL, DEFAULT_AMBILIGHT_MIN_INTERVAL
            )
        )
        now = time.monotonic()
        if (now - self._last_sync_at) < min_interval:
            return {"ok": True, "mode": "rate_limited"}

        if not self._guards_allow_sync():
            return {"ok": True, "mode": "guarded"}

        lights = list(self._entry.options.get(CONF_AMBILIGHT_LIGHTS) or [])
        seg_entities = list(self._entry.options.get(CONF_AMBILIGHT_SEGMENTS) or [])
        fallback_light = self._entry.options.get(CONF_AMBILIGHT_FALLBACK_LIGHT)
        targets = lights + seg_entities + ([fallback_light] if fallback_light else [])
        if not targets or (avg_rgb is None and not segments):
            return {"ok": True, "mode": "no_targets"}

        self._snapshot_lights(targets)
        self._last_sync_at = now
        self._active = True
        self.last_rgb = avg_rgb
        self.last_wallpaper_id = wallpaper_id or None

        transition = float(payload.get("transition", 3))
        if lights and avg_rgb is not None:
            await self._hass.services.async_call(
                "light",
                "turn_on",
                {
                    "entity_id": lights,
                    "rgb_color": list(avg_rgb),
                    "transition": transition,
                },
                blocking=False,
            )

        if seg_entities and segments:
            for idx, entity_id in enumerate(seg_entities):
                color = segments[idx % len(segments)]
                await self._hass.services.async_call(
                    "light",
                    "turn_on",
                    {
                        "entity_id": entity_id,
                        "rgb_color": list(color),
                        "transition": transition,
                    },
                    blocking=False,
                )
        elif fallback_light and avg_rgb is not None:
            await self._hass.services.async_call(
                "light",
                "turn_on",
                {
                    "entity_id": fallback_light,
                    "rgb_color": list(avg_rgb),
                    "transition": transition,
                },
                blocking=False,
            )

        return {
            "ok": True,
            "mode": "applied",
            "avg_rgb": list(avg_rgb) if avg_rgb else None,
            "segments_applied": len(seg_entities) if segments else 0,
        }
