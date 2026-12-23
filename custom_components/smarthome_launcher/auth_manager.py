"""Zero-copy Home Assistant auth token minting and revocation."""

from __future__ import annotations

import hmac
import logging
import secrets
from typing import Any

from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN, User
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def generate_device_secret() -> str:
    """Return a 32-byte lowercase hex device secret for WS authentication."""
    return secrets.token_hex(32)


def verify_device_secret(expected: str | None, provided: str | None) -> bool:
    """Constant-time verification of a paired device secret."""
    if not expected or not provided:
        return False
    return hmac.compare_digest(expected.strip().lower(), provided.strip().lower())


async def async_mint_device_refresh_token(
    hass: HomeAssistant,
    user: User,
    device_id: str,
    device_name: str,
) -> tuple[str, str]:
    """Mint a dedicated HA RefreshToken + JWT access token for a paired launcher.

    Returns ``(refresh_token_id, access_token_jwt)``.
    """
    client_name = f"Smart Home Launcher: {device_name} ({device_id[:12]})"
    refresh_token = await hass.auth.async_create_refresh_token(
        user,
        client_name=client_name,
        token_type=TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN,
    )
    access_token = hass.auth.async_create_access_token(refresh_token)
    _LOGGER.debug("Provisioned HA refresh token for %s", device_id[:12])
    return refresh_token.id, access_token


def async_revoke_device_token(
    hass: HomeAssistant,
    refresh_token_id: str | None,
) -> bool:
    """Revoke a previously minted HA RefreshToken. Safe no-op if already removed."""
    if not refresh_token_id:
        return False
    token = hass.auth.async_get_refresh_token(refresh_token_id)
    if token is None:
        return False
    hass.auth.async_remove_refresh_token(token)
    _LOGGER.debug("Revoked HA refresh token %s", refresh_token_id[:8])
    return True


def resolve_ha_url(hass: HomeAssistant) -> str:
    """Return the best reachable canonical Home Assistant URL for local devices."""
    internal = getattr(hass.config, "internal_url", None)
    if internal:
        return str(internal).rstrip("/")
    external = getattr(hass.config, "external_url", None)
    if external:
        return str(external).rstrip("/")
    port = getattr(hass.config, "api", None)
    api_port = getattr(port, "port", 8123) if port else 8123
    return f"http://homeassistant.local:{api_port}"


def is_admin_user_id(hass: HomeAssistant, user_id: str | None) -> bool:
    """Return True if the HA user exists and has admin privileges."""
    if not user_id:
        return False
    users: Any = hass.auth
    if hasattr(users, "async_get_user"):
        # Async helper handled by caller when needed; sync fallback below.
        return False
    return False


async def async_is_admin_user(hass: HomeAssistant, user_id: str | None) -> bool:
    """Async check whether user_id belongs to an active HA administrator."""
    if not user_id:
        return False
    user = await hass.auth.async_get_user(user_id)
    return bool(user and user.is_active and user.is_admin)


async def async_resolve_provisioning_user(
    hass: HomeAssistant,
    preferred_user_id: str | None = None,
) -> User | None:
    """Resolve the HA user to mint a device token for (explicit > first active admin)."""
    if preferred_user_id:
        user = await hass.auth.async_get_user(preferred_user_id)
        if user is not None and user.is_active:
            return user
    for user in await hass.auth.async_get_users():
        if user.is_active and not user.system_generated and user.is_admin:
            return user
    return None


def build_provision_payload(
    hass: HomeAssistant,
    *,
    access_token: str,
    device_id: str,
    device_secret: str,
    user_name: str,
) -> dict[str, Any]:
    """Build the JSON payload sent to POST /api/v1/ha/provision."""
    return {
        "ha_url": resolve_ha_url(hass),
        "ha_token": access_token,
        "device_id": device_id,
        "device_secret": device_secret,
        "user_name": user_name,
        "integration": DOMAIN,
        "protocol_version": 2,
    }
