"""Config Flow, Zeroconf discovery, Reauth, Reconfigure, and Options Flow."""

from __future__ import annotations

import logging
import uuid
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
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

try:
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
except ImportError:  # pragma: no cover
    from homeassistant.components.zeroconf import ZeroconfServiceInfo  # type: ignore[attr-defined,no-redef]

from .auth_manager import (
    async_mint_device_refresh_token,
    async_resolve_provisioning_user,
    build_provision_payload,
    generate_device_secret,
)
from .const import (
    AMBILIGHT_MODES,
    CONF_ADB_PAIR_CODE,
    CONF_ADB_PAIR_PORT,
    CONF_ADB_PORT,
    CONF_ALLOW_PRIVILEGED_ACTIONS,
    CONF_AMBILIGHT_ENABLED,
    CONF_AMBILIGHT_FALLBACK_LIGHT,
    CONF_AMBILIGHT_GUARD_ENTITIES,
    CONF_AMBILIGHT_LIGHTS,
    CONF_AMBILIGHT_MIN_INTERVAL,
    CONF_AMBILIGHT_MODE,
    CONF_AMBILIGHT_SEGMENTS,
    CONF_BRIEFING_CALENDARS,
    CONF_BRIEFING_ENERGY_ENTITY,
    CONF_BRIEFING_MEDIA_ENTITIES,
    CONF_BRIEFING_PRECIP_ENTITY,
    CONF_BRIEFING_TRANSIT_ENTITIES,
    CONF_BRIEFING_WARNING_ENTITY,
    CONF_BRIEFING_WEATHER_ENTITY,
    CONF_COMPANION_TOKEN,
    CONF_DEVICE_CLASS,
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_DEVICE_SECRET,
    CONF_HOST,
    CONF_PANEL_ENABLED,
    CONF_PARENT_PIN,
    CONF_PORT,
    CONF_REFRESH_TOKEN_ID,
    CONF_SCAN_INTERVAL,
    CONF_SETUP_MODE,
    CONF_USER_ID,
    DEFAULT_ADB_PORT,
    DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
    DEFAULT_AMBILIGHT_MIN_INTERVAL,
    DEFAULT_AMBILIGHT_MODE,
    DEFAULT_COMPANION_PORT,
    DEFAULT_PANEL_ENABLED,
    DEFAULT_SCAN_INTERVAL,
    DEVICE_CLASS_ANDROID_TV,
    DOMAIN,
    SETUP_MODE_ADB,
    SETUP_MODE_COMPANION,
    SETUP_MODE_REMOTE_V2,
)
from .exceptions import CannotConnect, PairingFailed
from .transport_adb import AdbTransport
from .transport_androidtv_remote import AndroidTvRemoteTransport
from .transport_companion import CompanionClient

_LOGGER = logging.getLogger(__name__)


class SmartHomeLauncherConfigFlow(ConfigFlow, domain=DOMAIN):
    """Multi-mode config flow for Smart Home Launcher & stock Android TVs."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered_host: str | None = None
        self._discovered_port: int = DEFAULT_COMPANION_PORT
        self._discovered_name: str | None = None
        self._discovered_device_id: str | None = None
        self._discovered_class: str = DEVICE_CLASS_ANDROID_TV
        self._remote_v2: AndroidTvRemoteTransport | None = None
        self._pending_mode: str = SETUP_MODE_COMPANION

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return SmartHomeLauncherOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let user pick setup mode."""
        return self.async_show_menu(
            step_id="user",
            menu_options=[
                "companion",
                "androidtv_remote",
                "adb",
            ],
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        """Handle Zeroconf discovery for Companion or Android TV Remote v2."""
        host = str(discovery_info.host)
        props = {
            k.decode() if isinstance(k, bytes) else str(k): (
                v.decode() if isinstance(v, bytes) else str(v)
            )
            for k, v in (discovery_info.properties or {}).items()
        }
        self._discovered_host = host
        self._discovered_port = int(discovery_info.port or DEFAULT_COMPANION_PORT)
        self._discovered_name = (
            props.get("name")
            or discovery_info.name.split("._", 1)[0]
            or host
        )
        self._discovered_device_id = props.get("device_id") or props.get("bt") or host
        self._discovered_class = props.get("device_class") or DEVICE_CLASS_ANDROID_TV

        await self.async_set_unique_id(self._discovered_device_id)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        self.context["title_placeholders"] = {"name": self._discovered_name}
        if "_androidtvremote2._tcp" in discovery_info.type:
            self._pending_mode = SETUP_MODE_REMOTE_V2
            return await self.async_step_androidtv_remote()
        self._pending_mode = SETUP_MODE_COMPANION
        return await self.async_step_companion()

    async def async_step_companion(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pair with Smart Home Launcher Companion (:8765) & mint zero-copy HA token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_COMPANION_PORT))
            pin = str(user_input.get("pin", "")).strip()
            session = async_get_clientsession(self.hass)
            client = CompanionClient(session, host, port)
            try:
                info = await client.async_get_info()
                device_id = str(
                    info.get("device_id")
                    or self._discovered_device_id
                    or uuid.uuid4().hex[:16]
                )
                device_name = str(
                    user_input.get(CONF_DEVICE_NAME)
                    or info.get("device_name")
                    or info.get("name")
                    or host
                )
                device_class = str(
                    info.get("device_class")
                    or self._discovered_class
                    or DEVICE_CLASS_ANDROID_TV
                )
                token = await client.async_pair(pin=pin, device_name="Home Assistant")
                device_secret = generate_device_secret()
                refresh_token_id: str | None = None
                user_id = self.context.get("user_id")
                user = await async_resolve_provisioning_user(self.hass, user_id)
                if user is not None:
                    refresh_token_id, access_token = (
                        await async_mint_device_refresh_token(
                            self.hass, user, device_id, device_name
                        )
                    )
                    user_id = user.id
                    try:
                        payload = build_provision_payload(
                            self.hass,
                            access_token=access_token,
                            device_id=device_id,
                            device_secret=device_secret,
                            user_name=user.name or "Home Assistant",
                        )
                        await client.async_provision_ha(payload)
                    except (CannotConnect, PairingFailed) as err:
                        _LOGGER.debug(
                            "Device %s does not yet accept /ha/provision: %s",
                            device_id,
                            err,
                        )
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=device_name,
                    data={
                        CONF_SETUP_MODE: SETUP_MODE_COMPANION,
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_DEVICE_ID: device_id,
                        CONF_DEVICE_NAME: device_name,
                        CONF_DEVICE_CLASS: device_class,
                        CONF_COMPANION_TOKEN: token,
                        CONF_DEVICE_SECRET: device_secret,
                        CONF_REFRESH_TOKEN_ID: refresh_token_id,
                        CONF_USER_ID: user_id,
                    },
                    options={
                        CONF_ALLOW_PRIVILEGED_ACTIONS: DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
                        CONF_PANEL_ENABLED: DEFAULT_PANEL_ENABLED,
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                    },
                )
            except PairingFailed:
                errors["base"] = "pairing_failed"
            except CannotConnect:
                errors["base"] = "cannot_connect"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=self._discovered_host or ""): str,
                vol.Optional(CONF_PORT, default=self._discovered_port): int,
                vol.Required("pin"): str,
                vol.Optional(
                    CONF_DEVICE_NAME, default=self._discovered_name or ""
                ): str,
            }
        )
        return self.async_show_form(
            step_id="companion", data_schema=schema, errors=errors
        )

    async def async_step_androidtv_remote(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start stock Android TV Remote v2 PIN pairing."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            name = str(user_input.get(CONF_DEVICE_NAME) or host).strip()
            device_id = self._discovered_device_id or f"remote_{host.replace('.', '_')}"
            self._discovered_host = host
            self._discovered_name = name
            self._discovered_device_id = device_id
            self._remote_v2 = AndroidTvRemoteTransport(
                self.hass, host, device_id=device_id
            )
            try:
                await self._remote_v2.async_start_pairing()
                return await self.async_step_androidtv_remote_pair()
            except (CannotConnect, PairingFailed):
                errors["base"] = "cannot_connect"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=self._discovered_host or ""): str,
                vol.Optional(
                    CONF_DEVICE_NAME, default=self._discovered_name or ""
                ): str,
            }
        )
        return self.async_show_form(
            step_id="androidtv_remote", data_schema=schema, errors=errors
        )

    async def async_step_androidtv_remote_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Finish Android TV Remote v2 pairing by verifying the TV PIN."""
        errors: dict[str, str] = {}
        if user_input is not None and self._remote_v2 is not None:
            try:
                await self._remote_v2.async_finish_pairing(str(user_input["pin"]))
                device_id = self._discovered_device_id or uuid.uuid4().hex[:16]
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=self._discovered_name or self._discovered_host or "Android TV",
                    data={
                        CONF_SETUP_MODE: SETUP_MODE_REMOTE_V2,
                        CONF_HOST: self._discovered_host,
                        CONF_DEVICE_ID: device_id,
                        CONF_DEVICE_NAME: self._discovered_name or self._discovered_host,
                        CONF_DEVICE_CLASS: DEVICE_CLASS_ANDROID_TV,
                        CONF_DEVICE_SECRET: generate_device_secret(),
                    },
                    options={
                        CONF_ALLOW_PRIVILEGED_ACTIONS: DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
                    },
                )
            except PairingFailed:
                errors["base"] = "pairing_failed"

        return self.async_show_form(
            step_id="androidtv_remote_pair",
            data_schema=vol.Schema({vol.Required("pin"): str}),
            errors=errors,
        )

    async def async_step_adb(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up ADB TCP or Android 11+ Wireless Debugging fallback."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            port = int(user_input.get(CONF_ADB_PORT, DEFAULT_ADB_PORT))
            name = str(user_input.get(CONF_DEVICE_NAME) or host).strip()
            pair_port = user_input.get(CONF_ADB_PAIR_PORT)
            pair_code = str(user_input.get(CONF_ADB_PAIR_CODE) or "").strip()
            adb = AdbTransport(self.hass, host, port)
            try:
                if pair_port and pair_code:
                    await adb.async_pair_wireless(int(pair_port), pair_code)
                ok = await adb.async_connect()
                await adb.async_disconnect()
                if not ok:
                    errors["base"] = "cannot_connect"
                else:
                    device_id = f"adb_{host.replace('.', '_')}_{port}"
                    await self.async_set_unique_id(device_id)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_SETUP_MODE: SETUP_MODE_ADB,
                            CONF_HOST: host,
                            CONF_ADB_PORT: port,
                            CONF_DEVICE_ID: device_id,
                            CONF_DEVICE_NAME: name,
                            CONF_DEVICE_CLASS: DEVICE_CLASS_ANDROID_TV,
                            CONF_DEVICE_SECRET: generate_device_secret(),
                        },
                        options={
                            CONF_ALLOW_PRIVILEGED_ACTIONS: DEFAULT_ALLOW_PRIVILEGED_ACTIONS,
                        },
                    )
            except PairingFailed:
                errors["base"] = "pairing_failed"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=self._discovered_host or ""): str,
                vol.Optional(CONF_ADB_PORT, default=DEFAULT_ADB_PORT): int,
                vol.Optional(CONF_DEVICE_NAME, default=self._discovered_name or ""): str,
                vol.Optional(CONF_ADB_PAIR_PORT): int,
                vol.Optional(CONF_ADB_PAIR_CODE): str,
            }
        )
        return self.async_show_form(step_id="adb", data_schema=schema, errors=errors)

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Start re-authentication flow for a revoked Companion token."""
        self._discovered_host = entry_data.get(CONF_HOST)
        self._discovered_port = int(entry_data.get(CONF_PORT, DEFAULT_COMPANION_PORT))
        self._discovered_name = entry_data.get(CONF_DEVICE_NAME)
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Re-pair Companion PIN and update entry token."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = CompanionClient(
                session,
                str(entry.data[CONF_HOST]),
                int(entry.data.get(CONF_PORT, DEFAULT_COMPANION_PORT)),
            )
            try:
                token = await client.async_pair(
                    pin=str(user_input["pin"]), device_name="Home Assistant"
                )
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={CONF_COMPANION_TOKEN: token},
                )
            except (CannotConnect, PairingFailed):
                errors["base"] = "pairing_failed"

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required("pin"): str}),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update host/port for an existing config entry."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(
                entry,
                data_updates={
                    CONF_HOST: str(user_input[CONF_HOST]).strip(),
                    CONF_PORT: int(user_input.get(CONF_PORT, DEFAULT_COMPANION_PORT)),
                },
            )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default=entry.data.get(CONF_HOST, "")): str,
                    vol.Optional(
                        CONF_PORT,
                        default=int(entry.data.get(CONF_PORT, DEFAULT_COMPANION_PORT)),
                    ): int,
                }
            ),
        )


class SmartHomeLauncherOptionsFlow(OptionsFlow):
    """Options flow for privileged controls, Ambilight, briefing, and privacy."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update per-device integration options."""
        if user_input is not None:
            merged = {**self.config_entry.options, **user_input}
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
                    CONF_SCAN_INTERVAL,
                    default=int(opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=10, max=300, step=5, mode=NumberSelectorMode.BOX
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
                ): EntitySelector(
                    EntitySelectorConfig(domain="light", multiple=True)
                ),
                vol.Optional(
                    CONF_AMBILIGHT_SEGMENTS,
                    default=list(opts.get(CONF_AMBILIGHT_SEGMENTS, [])),
                ): EntitySelector(
                    EntitySelectorConfig(domain="light", multiple=True)
                ),
                vol.Optional(
                    CONF_AMBILIGHT_FALLBACK_LIGHT,
                    default=opts.get(CONF_AMBILIGHT_FALLBACK_LIGHT),
                ): EntitySelector(EntitySelectorConfig(domain="light")),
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
                vol.Optional(
                    CONF_BRIEFING_WEATHER_ENTITY,
                    default=opts.get(CONF_BRIEFING_WEATHER_ENTITY),
                ): EntitySelector(EntitySelectorConfig(domain="weather")),
                vol.Optional(
                    CONF_BRIEFING_PRECIP_ENTITY,
                    default=opts.get(CONF_BRIEFING_PRECIP_ENTITY),
                ): EntitySelector(EntitySelectorConfig(domain="sensor")),
                vol.Optional(
                    CONF_BRIEFING_WARNING_ENTITY,
                    default=opts.get(CONF_BRIEFING_WARNING_ENTITY),
                ): EntitySelector(EntitySelectorConfig(domain="sensor")),
                vol.Optional(
                    CONF_BRIEFING_ENERGY_ENTITY,
                    default=opts.get(CONF_BRIEFING_ENERGY_ENTITY),
                ): EntitySelector(EntitySelectorConfig(domain="sensor")),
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
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
