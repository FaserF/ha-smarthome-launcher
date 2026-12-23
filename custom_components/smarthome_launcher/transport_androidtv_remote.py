"""Built-in Android TV Remote v2 fallback transport (androidtvremote2)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import STORAGE_KEY_REMOTE_CERTS
from .exceptions import CannotConnect, PairingFailed

_LOGGER = logging.getLogger(__name__)


class AndroidTvRemoteTransport:
    """Thin async wrapper around androidtvremote2 with managed cert storage."""

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        *,
        device_id: str,
        client_name: str = "Home Assistant",
        on_state_change: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self._hass = hass
        self.host = host
        self._device_id = device_id
        self._client_name = client_name
        self._on_state_change = on_state_change
        self._remote: Any | None = None
        self._connected = False

    @property
    def connected(self) -> bool:
        """Return True if Android TV Remote v2 session is active."""
        return self._connected and self._remote is not None

    def _cert_paths(self) -> tuple[str, str]:
        base = Path(self._hass.config.path(".storage", STORAGE_KEY_REMOTE_CERTS))
        base.mkdir(parents=True, exist_ok=True)
        safe_id = "".join(ch for ch in self._device_id if ch.isalnum() or ch in "-_")
        return str(base / f"{safe_id}_cert.pem"), str(base / f"{safe_id}_key.pem")

    def _ensure_remote(self) -> Any:
        if self._remote is not None:
            return self._remote
        try:
            from androidtvremote2 import AndroidTVRemote
        except ImportError as err:
            raise CannotConnect("androidtvremote2 is not installed") from err
        cert_file, key_file = self._cert_paths()
        self._remote = AndroidTVRemote(
            client_name=self._client_name,
            certfile=cert_file,
            keyfile=key_file,
            host=self.host,
            loop=self._hass.loop,
        )
        return self._remote

    async def async_start_pairing(self) -> None:
        """Generate cert if needed and begin PIN pairing on the TV."""
        remote = self._ensure_remote()
        await self._hass.async_add_executor_job(remote.async_generate_cert_if_missing)
        try:
            await remote.async_start_pairing()
        except Exception as err:
            raise PairingFailed(f"Remote v2 pairing start failed: {err}") from err

    async def async_finish_pairing(self, pin: str) -> None:
        """Submit the PIN displayed on the Android TV."""
        remote = self._ensure_remote()
        try:
            await remote.async_finish_pairing(pin.strip())
        except Exception as err:
            raise PairingFailed(f"Remote v2 PIN rejected: {err}") from err

    async def async_connect(self) -> bool:
        """Connect using existing paired certificates."""
        try:
            remote = self._ensure_remote()
            cert_file, _ = self._cert_paths()
            if not Path(cert_file).is_file():
                return False
            await remote.async_connect()
            self._connected = True
            self._attach_callbacks(remote)
            return True
        except Exception as err:
            _LOGGER.debug("Remote v2 connect failed for %s: %s", self.host, err)
            self._connected = False
            return False

    def _attach_callbacks(self, remote: Any) -> None:
        if self._on_state_change is None:
            return
        cb = self._on_state_change

        def _is_on(val: bool) -> None:
            cb({"screen_on": val})

        def _app(val: str) -> None:
            cb({"foreground_app": val})

        def _vol(val: dict[str, Any]) -> None:
            cb(
                {
                    "volume_level": val.get("level"),
                    "is_volume_muted": val.get("muted"),
                }
            )

        def _avail(val: bool) -> None:
            self._connected = val
            cb({"available": val})

        if hasattr(remote, "add_is_on_updated_callback"):
            remote.add_is_on_updated_callback(_is_on)
        if hasattr(remote, "add_current_app_updated_callback"):
            remote.add_current_app_updated_callback(_app)
        if hasattr(remote, "add_volume_info_updated_callback"):
            remote.add_volume_info_updated_callback(_vol)
        if hasattr(remote, "add_is_available_updated_callback"):
            remote.add_is_available_updated_callback(_avail)

    async def async_disconnect(self) -> None:
        """Disconnect cleanly."""
        self._connected = False
        if self._remote is not None and hasattr(self._remote, "disconnect"):
            try:
                self._remote.disconnect()
            except Exception as err:
                _LOGGER.debug("Remote v2 disconnect error: %s", err)

    async def async_send_key(self, key: str) -> None:
        """Send an Android TV Remote v2 keycode."""
        if not self.connected or self._remote is None:
            raise CannotConnect("Android TV Remote v2 is not connected")
        self._remote.send_key_command(key)

    async def async_launch_app(self, app_link: str) -> None:
        """Launch an app or deep link over Remote v2."""
        if not self.connected or self._remote is None:
            raise CannotConnect("Android TV Remote v2 is not connected")
        self._remote.send_launch_app_command(app_link)

    def get_snapshot(self) -> dict[str, Any]:
        """Read current cached state from androidtvremote2."""
        if self._remote is None:
            return {}
        vol_info = getattr(self._remote, "volume_info", None) or {}
        return {
            "screen_on": getattr(self._remote, "is_on", None),
            "foreground_app": getattr(self._remote, "current_app", None),
            "volume_level": vol_info.get("level")
            if isinstance(vol_info, dict)
            else None,
            "is_volume_muted": (
                vol_info.get("muted") if isinstance(vol_info, dict) else None
            ),
        }
