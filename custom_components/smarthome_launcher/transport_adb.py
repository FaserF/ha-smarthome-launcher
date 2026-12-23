"""Built-in async ADB fallback transport (adb-shell + Wireless Debugging)."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DEFAULT_ADB_PORT, STORAGE_KEY_ADB_KEYS
from .exceptions import CannotConnect, PairingFailed

_LOGGER = logging.getLogger(__name__)


class AdbTransport:
    """Serialized ADB TCP / Android 11+ Wireless Debugging transport."""

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        port: int = DEFAULT_ADB_PORT,
    ) -> None:
        self._hass = hass
        self.host = host
        self.port = port
        self._device: Any | None = None
        self._lock = asyncio.Lock()
        self._connected = False

    @property
    def connected(self) -> bool:
        """Return True if an ADB session is currently open."""
        return self._connected and self._device is not None

    def _key_paths(self) -> tuple[str, str]:
        base = Path(self._hass.config.path(".storage", STORAGE_KEY_ADB_KEYS))
        base.mkdir(parents=True, exist_ok=True)
        return str(base / "adbkey"), str(base / "adbkey.pub")

    def _load_signer(self) -> Any:
        try:
            from adb_shell.auth.keygen import keygen
            from adb_shell.auth.sign_pythonrsa import PythonRSASigner
        except ImportError as err:
            raise CannotConnect("adb-shell is not installed") from err
        priv_path, pub_path = self._key_paths()
        if not Path(priv_path).is_file():
            keygen(priv_path)
        return (
            PythonRSASigner.FromRSAKeyPath(priv_path)
            if hasattr(PythonRSASigner, "FromRSAKeyPath")
            else PythonRSASigner(
                Path(pub_path).read_text(encoding="utf-8"),
                Path(priv_path).read_text(encoding="utf-8"),
            )
        )

    async def async_pair_wireless(self, pair_port: int, pair_code: str) -> None:
        """Pair with Android 11+ Wireless Debugging via SPAKE2."""
        try:
            from adb_shell_wifi.adb_device import AdbDeviceTcpWifi
        except ImportError as err:
            raise PairingFailed("adb-shell-wifi is not installed") from err

        def _do_pair() -> None:
            signer = self._load_signer()
            dev = AdbDeviceTcpWifi(self.host, pair_port)
            dev.pair(pair_code.strip(), rsa_keys=[signer])

        try:
            await self._hass.async_add_executor_job(_do_pair)
        except Exception as err:
            raise PairingFailed(f"ADB wireless pairing failed: {err}") from err

    async def async_connect(self) -> bool:
        """Connect to ADB TCP (no-op if already connected)."""
        async with self._lock:
            if self._connected and self._device is not None:
                return True
            try:
                from adb_shell.adb_device import AdbDeviceTcp
            except ImportError:
                return False

            def _do_connect() -> Any:
                signer = self._load_signer()
                dev = AdbDeviceTcp(
                    self.host, self.port, default_transport_timeout_s=5.0
                )
                dev.connect(rsa_keys=[signer], auth_timeout_s=5.0)
                return dev

            try:
                self._device = await self._hass.async_add_executor_job(_do_connect)
                self._connected = True
                return True
            except Exception as err:
                _LOGGER.debug(
                    "ADB connect failed for %s:%s: %s", self.host, self.port, err
                )
                self._device = None
                self._connected = False
                return False

    async def async_disconnect(self) -> None:
        """Close the ADB socket cleanly."""
        async with self._lock:
            dev = self._device
            self._device = None
            self._connected = False
            if dev is not None:
                try:
                    await self._hass.async_add_executor_job(dev.close)
                except Exception as err:
                    _LOGGER.debug("ADB close error: %s", err)

    async def async_shell(self, command: str) -> str:
        """Run a serialized shell command over ADB."""
        if not await self.async_connect() or self._device is None:
            raise CannotConnect(f"ADB unreachable at {self.host}:{self.port}")
        async with self._lock:
            try:
                assert self._device is not None
                return str(
                    await self._hass.async_add_executor_job(self._device.shell, command)
                )
            except Exception as err:
                self._connected = False
                self._device = None
                raise CannotConnect(f"ADB shell failed: {err}") from err

    async def async_send_key(self, keyevent: str) -> None:
        """Inject a keyevent via ADB input."""
        await self.async_shell(f"input keyevent {keyevent}")

    async def async_launch_app(self, package_name: str) -> None:
        """Launch an app package via monkey."""
        await self.async_shell(
            f"monkey -p {package_name} -c android.intent.category.LEANBACK_LAUNCHER 1"
        )

    async def async_screencap(self) -> bytes:
        """Capture a raw PNG screenshot via ADB exec-out screencap."""
        if not await self.async_connect() or self._device is None:
            raise CannotConnect("ADB unreachable for screenshot")
        async with self._lock:
            try:
                assert self._device is not None
                data = await self._hass.async_add_executor_job(
                    self._device.shell, "screencap -p", None, None, None, False
                )
                return bytes(data)
            except Exception as err:
                raise CannotConnect(f"ADB screencap failed: {err}") from err
