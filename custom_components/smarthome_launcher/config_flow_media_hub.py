"""Media Hub & Companion webhook config flow steps."""

from __future__ import annotations

import secrets
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_API_KEY,
    CONF_AUDIO_FORMAT,
    CONF_DEVICE_NAME,
    CONF_HOST,
    CONF_PORT,
    CONF_SETUP_MODE,
    CONF_WEBHOOK_ID,
    DEFAULT_AUDIO_FORMAT,
    DEFAULT_MEDIA_HUB_PORT,
    SETUP_MODE_MEDIA_HUB,
    SETUP_MODE_MEDIA_HUB_COMPANION,
)
from .exceptions import CannotConnect, InvalidAuth
from .media_hub_client import read_local_media_hub_token


class MediaHubFlowMixin:
    """Mixin providing Media Hub add-on/server and Companion webhook flow steps."""

    hass: Any
    _discovered_host: str | None

    async def async_step_media_hub(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure Media Hub add-on or standalone server (replaces ha-revera)."""
        from . import config_flow as _cf

        errors: dict[str, str] = {}
        session = async_get_clientsession(self.hass)
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_MEDIA_HUB_PORT))
            api_key = str(user_input.get(CONF_API_KEY) or "").strip()
            if not api_key:
                api_key = read_local_media_hub_token()
            client = _cf.MediaHubApiClient(host, port, session, api_key=api_key)
            try:
                await client.get_status()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                unique = f"media_hub_{host}_{port}"
                await self.async_set_unique_id(unique)  # type: ignore[attr-defined]
                self._abort_if_unique_id_configured()  # type: ignore[attr-defined]
                return self.async_create_entry(  # type: ignore[attr-defined]
                    title=f"Media Hub ({host})",
                    data={
                        CONF_SETUP_MODE: SETUP_MODE_MEDIA_HUB,
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_API_KEY: api_key,
                    },
                    options={CONF_AUDIO_FORMAT: DEFAULT_AUDIO_FORMAT},
                )

        default_host = (
            self._discovered_host
            or await _cf.async_probe_media_hub_host(
                session, DEFAULT_MEDIA_HUB_PORT, read_local_media_hub_token()
            )
            or "127.0.0.1"
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=default_host): str,
                vol.Optional(CONF_PORT, default=DEFAULT_MEDIA_HUB_PORT): int,
                vol.Optional(CONF_API_KEY, default=""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="media_hub", data_schema=schema, errors=errors
        )

    async def async_step_media_hub_companion(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure webhook-based Companion mode for the Revera Android/TV JS extension."""
        if user_input is not None:
            wid = secrets.token_urlsafe(24)
            name = str(
                user_input.get(CONF_DEVICE_NAME) or "Media Hub Companion"
            ).strip()
            await self.async_set_unique_id(f"media_hub_companion_{wid}")  # type: ignore[attr-defined]
            self._abort_if_unique_id_configured()  # type: ignore[attr-defined]
            return self.async_create_entry(  # type: ignore[attr-defined]
                title=name,
                data={
                    CONF_SETUP_MODE: SETUP_MODE_MEDIA_HUB_COMPANION,
                    CONF_DEVICE_NAME: name,
                    CONF_WEBHOOK_ID: wid,
                },
            )
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="media_hub_companion",
            data_schema=vol.Schema(
                {vol.Optional(CONF_DEVICE_NAME, default="Media Hub Companion"): str}
            ),
        )
