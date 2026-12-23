"""Custom exceptions for the Smart Home Launcher integration."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN


class SmartHomeLauncherError(HomeAssistantError):
    """Base error for Smart Home Launcher."""

    translation_domain = DOMAIN


class CannotConnect(SmartHomeLauncherError):
    """Raised when the device cannot be reached."""

    translation_key = "cannot_connect"


class InvalidAuth(SmartHomeLauncherError):
    """Raised when authentication or pairing credentials are rejected."""

    translation_key = "invalid_auth"


class PairingFailed(SmartHomeLauncherError):
    """Raised when PIN/QR pairing fails."""

    translation_key = "pairing_failed"


class PrivilegedActionDisabled(SmartHomeLauncherError):
    """Raised when a privileged action is invoked while disabled in options."""

    translation_key = "privileged_action_disabled"


class CommandTimeout(SmartHomeLauncherError):
    """Raised when a device command times out."""

    translation_key = "command_timeout"
