"""Options flow for Smart Home Launcher (privileged gate, Ambilight, briefing, MCP)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlowResult, OptionsFlow
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    AMBILIGHT_MODES,
    AUDIO_FORMATS,
    CONF_ALLOW_PRIVILEGED_ACTIONS,
    CONF_AMBIENT_DASHBOARD_PATH,
    CONF_AMBILIGHT_ENABLED,
    CONF_AMBILIGHT_FALLBACK_LIGHT,
    CONF_AMBILIGHT_GUARD_ENTITIES,
    CONF_AMBILIGHT_LIGHTS,
    CONF_AMBILIGHT_MIN_INTERVAL,
    CONF_AMBILIGHT_MODE,
    CONF_AMBILIGHT_SEGMENTS,
    CONF_AUDIO_FORMAT,
    CONF_BRIEFING_CALENDARS,
    CONF_BRIEFING_ENERGY_ENTITY,
    CONF_BRIEFING_MEDIA_ENTITIES,
    CONF_BRIEFING_PRECIP_ENTITY,
    CONF_BRIEFING_TRANSIT_ENTITIES,
    CONF_BRIEFING_WARNING_ENTITY,
    CONF_BRIEFING_WEATHER_ENTITY,
    CONF_CUSTOM_WALLPAPER_URLS,
    CONF_FORCE_LOCALE,
    CONF_IDLE_DIM_LEVEL,
    CONF_LINKED_MEDIA_PLAYERS,
    CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES,
    CONF_PANEL_ENABLED,
    CONF_PARENT_PIN,
    CONF_PEXELS_API_KEY,
    CONF_PIXABAY_API_KEY,
    CONF_PRIMARY_MEDIA_PLAYER,
    CONF_SCAN_INTERVAL,
    CONF_SYNC_EXCLUDED_ENTITIES,
    CONF_WALLPAPER_CATEGORY,
    CONF_WALLPAPER_INTERVAL_SECONDS,
    CONF_WALLPAPER_MODE,
    CONF_WALLPAPER_MOTION,
    CONF_WALLPAPER_TYPE,
    DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
    DEFAULT_AMBIENT_DASHBOARD_PATH,
    DEFAULT_AMBILIGHT_MIN_INTERVAL,
    DEFAULT_AMBILIGHT_MODE,
    DEFAULT_AUDIO_FORMAT,
    DEFAULT_FORCE_LOCALE,
    DEFAULT_IDLE_DIM_LEVEL,
    DEFAULT_LIVE_WALLPAPER_TIMEOUT_MINUTES,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_WALLPAPER_CATEGORY,
    DEFAULT_WALLPAPER_INTERVAL_SECONDS,
    DEFAULT_WALLPAPER_MODE,
    DEFAULT_WALLPAPER_MOTION,
    DEFAULT_WALLPAPER_TYPE,
    VALID_FORCE_LOCALES,
    WALLPAPER_CATEGORIES,
    WALLPAPER_MODES,
    WALLPAPER_TYPES,
)


def _opt_entity_key(opts: dict[str, Any], key: str) -> vol.Optional:
    """Return an optional voluptuous key without a None default for EntitySelector."""
    val = opts.get(key)
    if val:
        return vol.Optional(key, description={"suggested_value": val})
    return vol.Optional(key)


class SmartHomeLauncherOptionsFlow(OptionsFlow):
    """Options flow for privileged controls, Ambilight, briefing, and privacy."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update per-device integration options."""
        if user_input is not None:
            merged = {**self.config_entry.options, **user_input}
            try:
                from faserf_ha_templates.mcp_server_base import (  # type: ignore[import-not-found]
                    ensure_ha_mcp_token,
                )
            except ImportError:
                from .mcp_server_base import ensure_ha_mcp_token

            ensure_ha_mcp_token(merged)
            return self.async_create_entry(title="", data=merged)

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_ALLOW_PRIVILEGED_ACTIONS,
                    default=bool(
                        opts.get(
                            CONF_ALLOW_PRIVILEGED_ACTIONS,
                            DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
                        )
                    ),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_PARENT_PIN,
                    default=str(opts.get(CONF_PARENT_PIN, "")),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Optional(
                    CONF_PANEL_ENABLED,
                    default=bool(opts.get(CONF_PANEL_ENABLED, DEFAULT_PANEL_ENABLED)),
                ): BooleanSelector(),
                vol.Optional(
                    "update_channel",
                    default=str(opts.get("update_channel", "stable")),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=["stable", "beta", "dev"],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=int(opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=10, max=300, step=5, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_AUDIO_FORMAT,
                    default=str(opts.get(CONF_AUDIO_FORMAT, DEFAULT_AUDIO_FORMAT)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(AUDIO_FORMATS),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_AMBILIGHT_ENABLED,
                    default=bool(opts.get(CONF_AMBILIGHT_ENABLED, False)),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_AMBILIGHT_MODE,
                    default=str(opts.get(CONF_AMBILIGHT_MODE, DEFAULT_AMBILIGHT_MODE)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(AMBILIGHT_MODES),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_AMBILIGHT_LIGHTS,
                    default=list(opts.get(CONF_AMBILIGHT_LIGHTS, [])),
                ): EntitySelector(EntitySelectorConfig(domain="light", multiple=True)),
                vol.Optional(
                    CONF_AMBILIGHT_SEGMENTS,
                    default=list(opts.get(CONF_AMBILIGHT_SEGMENTS, [])),
                ): EntitySelector(EntitySelectorConfig(domain="light", multiple=True)),
                _opt_entity_key(opts, CONF_AMBILIGHT_FALLBACK_LIGHT): EntitySelector(
                    EntitySelectorConfig(domain="light")
                ),
                vol.Optional(
                    CONF_AMBILIGHT_MIN_INTERVAL,
                    default=float(
                        opts.get(
                            CONF_AMBILIGHT_MIN_INTERVAL, DEFAULT_AMBILIGHT_MIN_INTERVAL
                        )
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=2, max=120, step=1, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_AMBILIGHT_GUARD_ENTITIES,
                    default=list(opts.get(CONF_AMBILIGHT_GUARD_ENTITIES, [])),
                ): EntitySelector(EntitySelectorConfig(multiple=True)),
                _opt_entity_key(opts, CONF_PRIMARY_MEDIA_PLAYER): EntitySelector(
                    EntitySelectorConfig(domain="media_player")
                ),
                vol.Optional(
                    CONF_LINKED_MEDIA_PLAYERS,
                    default=list(opts.get(CONF_LINKED_MEDIA_PLAYERS, [])),
                ): EntitySelector(
                    EntitySelectorConfig(domain="media_player", multiple=True)
                ),
                vol.Optional(
                    CONF_AMBIENT_DASHBOARD_PATH,
                    default=str(
                        opts.get(
                            CONF_AMBIENT_DASHBOARD_PATH,
                            DEFAULT_AMBIENT_DASHBOARD_PATH,
                        )
                    ),
                ): TextSelector(),
                vol.Optional(
                    CONF_WALLPAPER_TYPE,
                    default=str(opts.get(CONF_WALLPAPER_TYPE, DEFAULT_WALLPAPER_TYPE)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(WALLPAPER_TYPES),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_WALLPAPER_MODE,
                    default=str(opts.get(CONF_WALLPAPER_MODE, DEFAULT_WALLPAPER_MODE)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(WALLPAPER_MODES),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_WALLPAPER_CATEGORY,
                    default=str(
                        opts.get(CONF_WALLPAPER_CATEGORY, DEFAULT_WALLPAPER_CATEGORY)
                    ),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(WALLPAPER_CATEGORIES),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_WALLPAPER_INTERVAL_SECONDS,
                    default=int(
                        opts.get(
                            CONF_WALLPAPER_INTERVAL_SECONDS,
                            DEFAULT_WALLPAPER_INTERVAL_SECONDS,
                        )
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=15, max=1800, step=15, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES,
                    default=int(
                        opts.get(
                            CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES,
                            DEFAULT_LIVE_WALLPAPER_TIMEOUT_MINUTES,
                        )
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=0, max=120, step=1, mode=NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_IDLE_DIM_LEVEL,
                    default=float(opts.get(CONF_IDLE_DIM_LEVEL, DEFAULT_IDLE_DIM_LEVEL)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=0.0, max=0.95, step=0.05, mode=NumberSelectorMode.SLIDER
                    )
                ),
                vol.Optional(
                    CONF_FORCE_LOCALE,
                    default=str(opts.get(CONF_FORCE_LOCALE, DEFAULT_FORCE_LOCALE)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(VALID_FORCE_LOCALES),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_WALLPAPER_MOTION,
                    default=bool(
                        opts.get(CONF_WALLPAPER_MOTION, DEFAULT_WALLPAPER_MOTION)
                    ),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_PIXABAY_API_KEY,
                    default=str(opts.get(CONF_PIXABAY_API_KEY, "")),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Optional(
                    CONF_PEXELS_API_KEY,
                    default=str(opts.get(CONF_PEXELS_API_KEY, "")),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Optional(
                    CONF_CUSTOM_WALLPAPER_URLS,
                    default=str(opts.get(CONF_CUSTOM_WALLPAPER_URLS, "")),
                ): TextSelector(TextSelectorConfig(multiline=True)),
                _opt_entity_key(opts, CONF_BRIEFING_WEATHER_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="weather")
                ),
                _opt_entity_key(opts, CONF_BRIEFING_PRECIP_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor")
                ),
                _opt_entity_key(opts, CONF_BRIEFING_WARNING_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor")
                ),
                _opt_entity_key(opts, CONF_BRIEFING_ENERGY_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor")
                ),
                vol.Optional(
                    CONF_BRIEFING_CALENDARS,
                    default=list(opts.get(CONF_BRIEFING_CALENDARS, [])),
                ): EntitySelector(
                    EntitySelectorConfig(domain="calendar", multiple=True)
                ),
                vol.Optional(
                    CONF_BRIEFING_MEDIA_ENTITIES,
                    default=list(opts.get(CONF_BRIEFING_MEDIA_ENTITIES, [])),
                ): EntitySelector(
                    EntitySelectorConfig(domain="media_player", multiple=True)
                ),
                vol.Optional(
                    CONF_BRIEFING_TRANSIT_ENTITIES,
                    default=list(opts.get(CONF_BRIEFING_TRANSIT_ENTITIES, [])),
                ): EntitySelector(EntitySelectorConfig(multiple=True)),
                vol.Optional(
                    CONF_SYNC_EXCLUDED_ENTITIES,
                    default=str(opts.get(CONF_SYNC_EXCLUDED_ENTITIES, "")),
                ): TextSelector(TextSelectorConfig(multiline=True)),
                vol.Optional(
                    "mcp_enabled",
                    default=bool(opts.get("mcp_enabled", False)),
                ): BooleanSelector(),
                vol.Optional(
                    "mcp_api_token",
                    default=str(opts.get("mcp_api_token", "")),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Optional(
                    "mcp_read_only",
                    default=bool(opts.get("mcp_read_only", False)),
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
