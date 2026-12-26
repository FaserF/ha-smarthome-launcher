"""Local push REST + WebSocket client for Smart Home Launcher Companion (:8765)."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any

import aiohttp

from .const import (
    DEFAULT_COMPANION_PORT,
    DEFAULT_REQUEST_TIMEOUT,
    MAX_WS_FRAME_BYTES,
)
from .exceptions import CannotConnect, CommandTimeout, InvalidAuth, PairingFailed

_LOGGER = logging.getLogger(__name__)


class CompanionClient:
    """Async client for TvCompanionServer / DesktopCompanionServer (:8765)."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int = DEFAULT_COMPANION_PORT,
        token: str | None = None,
        *,
        use_tls: bool = False,
        on_event: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self._session = session
        self.host = host
        self.port = port
        self.token = token
        self.use_tls = use_tls
        self._on_event = on_event
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._ws_task: asyncio.Task[None] | None = None
        self._connected = False
        self._closing = False

    @property
    def connected(self) -> bool:
        """Return True if the persistent /ws connection is live."""
        return self._connected and self._ws is not None and not self._ws.closed

    @property
    def _base_url(self) -> str:
        scheme = "https" if self.use_tls else "http"
        return f"{scheme}://{self.host}:{self.port}"

    @property
    def _ws_url(self) -> str:
        scheme = "wss" if self.use_tls else "ws"
        token_q = f"?token={self.token}" if self.token else ""
        return f"{scheme}://{self.host}:{self.port}/ws{token_q}"

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        raw_bytes: bytes | None = None,
        timeout: float = DEFAULT_REQUEST_TIMEOUT,
        auth_required: bool = True,
    ) -> Any:
        url = f"{self._base_url}{path}"
        headers = self._headers() if auth_required else {"Accept": "application/json"}
        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                json=json_body,
                data=raw_bytes,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status in (401, 403):
                    raise InvalidAuth("Companion token rejected")
                if raw_bytes is None and resp.content_type == "image/png":
                    if resp.status >= 400:
                        raise CannotConnect(f"Screenshot HTTP {resp.status}")
                    return await resp.read()
                if resp.status == 404:
                    return None
                text = await resp.text()
                if resp.status >= 400:
                    raise CannotConnect(f"HTTP {resp.status}: {text[:160]}")
                return json.loads(text) if text else {}
        except InvalidAuth:
            raise
        except CannotConnect:
            raise
        except TimeoutError as err:
            raise CommandTimeout(f"Companion timeout on {path}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"Companion unreachable at {url}: {err}") from err
        except json.JSONDecodeError as err:
            raise CannotConnect(f"Invalid JSON from Companion {path}") from err

    async def async_get_info(self) -> dict[str, Any]:
        """Fetch unauthenticated /api/v1/info metadata."""
        data = await self._request("GET", "/api/v1/info", auth_required=False)
        return data if isinstance(data, dict) else {}

    async def async_pair(
        self,
        *,
        pin: str | None = None,
        secret: str | None = None,
        device_name: str = "Home Assistant",
    ) -> str:
        """Pair with the Companion server and return the Bearer token."""
        body: dict[str, Any] = {"device_name": device_name}
        if pin:
            body["pin"] = pin.strip()
        if secret:
            body["secret"] = secret.strip()
        try:
            data = await self._request(
                "POST", "/api/v1/pair", json_body=body, auth_required=False
            )
        except (InvalidAuth, CannotConnect) as err:
            raise PairingFailed(f"Companion pairing failed: {err}") from err
        token = str((data or {}).get("token") or "").strip()
        if not token:
            raise PairingFailed("Companion pairing response missing token")
        self.token = token
        return token

    async def async_provision_ha(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Push zero-copy HA URL, token, and WS device secret to the launcher."""
        data = await self._request("POST", "/api/v1/ha/provision", json_body=payload)
        return data if isinstance(data, dict) else {}

    async def async_deprovision_ha(self) -> None:
        """Ask the launcher to clear the provisioned HA session."""
        await self._request("POST", "/api/v1/ha/deprovision", json_body={})

    async def async_get_vitals(self) -> dict[str, Any]:
        """Return live vitals snapshot."""
        data = await self._request("GET", "/api/v1/vitals")
        return data if isinstance(data, dict) else {}

    async def async_get_apps(self) -> list[dict[str, Any]]:
        """Return installed launchable apps."""
        data = await self._request("GET", "/api/v1/apps")
        if isinstance(data, dict):
            apps = data.get("apps", [])
            return apps if isinstance(apps, list) else []
        return data if isinstance(data, list) else []

    async def async_launch_app(self, package_name: str) -> None:
        """Launch an app by package name."""
        await self._request(
            "POST", "/api/v1/apps/launch", json_body={"package": package_name}
        )

    async def async_uninstall_app(self, package_name: str) -> None:
        """Uninstall an app (privileged action)."""
        await self._request(
            "POST", "/api/v1/apps/uninstall", json_body={"package": package_name}
        )

    async def async_stop_process(self, package_name: str) -> None:
        """Force-stop a running process."""
        await self._request(
            "POST", "/api/v1/processes/stop", json_body={"package": package_name}
        )

    async def async_send_key(self, key: str) -> None:
        """Send a remote key command."""
        if self.connected and self._ws is not None:
            await self._ws.send_json({"type": "key", "key": key})
            return
        await self._request("POST", "/api/v1/remote/key", json_body={"key": key})

    async def async_send_text(self, text: str) -> None:
        """Send text input to the active field."""
        await self._request("POST", "/api/v1/remote/text", json_body={"text": text})

    async def async_send_pointer(self, payload: dict[str, Any]) -> None:
        """Send pointer tap/swipe event."""
        await self._request("POST", "/api/v1/remote/pointer", json_body=payload)

    async def async_media_command(self, action: str, **extra: Any) -> None:
        """Send a media playback command (play_media, seek, volume_set, etc.)."""
        await self._request(
            "POST",
            "/api/v1/media/command",
            json_body={"action": action, **extra},
        )

    async def async_get_screenshot(self) -> bytes | None:
        """Capture an on-demand PNG screenshot via Companion."""
        url = f"{self._base_url}/api/v1/screenshot"
        try:
            async with self._session.get(
                url,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=DEFAULT_REQUEST_TIMEOUT),
            ) as resp:
                if resp.status in (401, 403):
                    raise InvalidAuth("Companion token rejected")
                if resp.status >= 400:
                    return None
                return await resp.read()
        except InvalidAuth:
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"Screenshot failed: {err}") from err

    async def async_get_updates(self) -> list[dict[str, Any]]:
        """Fetch local device Update Store items (returns [] on older servers)."""
        data = await self._request("GET", "/api/v1/updates")
        if isinstance(data, dict):
            items = data.get("updates") or data.get("items") or []
            return items if isinstance(items, list) else []
        return data if isinstance(data, list) else []

    async def async_check_updates(self) -> None:
        """Trigger a refresh across all local device updaters."""
        await self._request("POST", "/api/v1/updates/check", json_body={})

    async def async_install_update(
        self, item_id: str, version: str | None = None
    ) -> dict[str, Any]:
        """Trigger an install for an Update Store item."""
        body: dict[str, Any] = {"id": item_id}
        if version:
            body["version"] = version
        data = await self._request(
            "POST", "/api/v1/updates/install", json_body=body, timeout=60
        )
        return data if isinstance(data, dict) else {}

    async def async_update_all(self) -> dict[str, Any]:
        """Trigger updates for all pending Update Store items."""
        return await self.async_install_update("all")

    async def async_set_tweak(self, key: str, value: Any) -> dict[str, Any]:
        """Apply a device tweak (e.g. private_dns, animation_scale, clear_caches)."""
        data = await self._request(
            "POST", "/api/v1/tweaks", json_body={"key": key, "value": value}
        )
        return data if isinstance(data, dict) else {}

    async def async_debloat_package(
        self, package_name: str, *, undo: bool = False
    ) -> dict[str, Any]:
        """Disable or re-enable a package via safe debloat."""
        path = "/api/v1/debloat/undo" if undo else "/api/v1/debloat/apply"
        data = await self._request("POST", path, json_body={"packages": [package_name]})
        return data if isinstance(data, dict) else {}

    async def async_install_apk_from_url(self, url: str) -> dict[str, Any]:
        """Install an APK/split-APK bundle referenced by local path or HTTP(S) URL."""
        if url.startswith(("http://", "https://")):
            async with self._session.get(
                url, timeout=aiohttp.ClientTimeout(total=120)
            ) as dl:
                dl.raise_for_status()
                apk_bytes = await dl.read()
            headers = self._headers()
            headers["Content-Type"] = "application/vnd.android.package-archive"
            async with self._session.post(
                f"{self._base_url}/api/v1/install",
                data=apk_bytes,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {}
        data = await self._request(
            "POST", "/api/v1/install/from_path", json_body={"path": url}, timeout=120
        )
        return data if isinstance(data, dict) else {}

    async def async_shell(self, command: str) -> dict[str, Any]:
        """Execute a loopback ADB shell command via Companion."""
        data = await self._request(
            "POST", "/api/v1/shell", json_body={"command": command}, timeout=30
        )
        return data if isinstance(data, dict) else {}

    async def async_download_file(self, device_path: str) -> bytes:
        """Download raw bytes from the device via Companion `/api/v1/files`."""
        url = f"{self._base_url}/api/v1/files"
        try:
            async with self._session.get(
                url,
                params={"path": device_path},
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=60),
            ) as resp:
                if resp.status in (401, 403):
                    raise InvalidAuth("Companion token rejected")
                if resp.status >= 400:
                    raise CannotConnect(f"File download failed: HTTP {resp.status}")
                return await resp.read()
        except InvalidAuth:
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"File download failed: {err}") from err

    async def async_upload_file(self, device_path: str, payload: bytes) -> dict[str, Any]:
        """Upload raw bytes to the device via Companion `/api/v1/files`."""
        headers = self._headers()
        headers["Content-Type"] = "application/octet-stream"
        url = f"{self._base_url}/api/v1/files"
        try:
            async with self._session.post(
                url,
                params={"path": device_path},
                data=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=60),
            ) as resp:
                if resp.status in (401, 403):
                    raise InvalidAuth("Companion token rejected")
                if resp.status >= 400:
                    raise CannotConnect(f"File upload failed: HTTP {resp.status}")
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {"ok": True}
        except InvalidAuth:
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"File upload failed: {err}") from err

    async def async_learn_sendevent(self, duration_s: int = 8) -> dict[str, Any]:
        """Request an on-device `getevent` capture burst via Companion self-ADB."""
        data = await self._request(
            "POST",
            "/api/v1/learn_sendevent",
            json_body={"duration_s": max(2, min(int(duration_s), 15))},
            timeout=30,
        )
        return data if isinstance(data, dict) else {}

    async def async_get_settings_snapshot(self) -> dict[str, Any]:
        """Fetch secret-redacted launcher settings snapshot."""
        data = await self._request("GET", "/api/v1/settings/snapshot")
        return data if isinstance(data, dict) else {}

    async def async_apply_settings_patch(self, patch: dict[str, Any]) -> dict[str, Any]:
        """Push a whitelisted settings patch to the launcher."""
        data = await self._request(
            "POST", "/api/v1/settings/patch", json_body={"patch": patch}
        )
        return data if isinstance(data, dict) else {}

    async def async_export_backup(self) -> dict[str, Any]:
        """Trigger a local configuration backup export."""
        data = await self._request(
            "POST", "/api/v1/backup/export", json_body={}, timeout=60
        )
        return data if isinstance(data, dict) else {}

    async def async_restore_backup(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Trigger a configuration backup restore."""
        data = await self._request(
            "POST", "/api/v1/backup/restore", json_body=payload, timeout=60
        )
        return data if isinstance(data, dict) else {}

    async def async_start_ws(self) -> None:
        """Start the persistent /ws push listener loop."""
        if not self.token:
            return
        self._closing = False
        if self._ws_task is None or self._ws_task.done():
            self._ws_task = asyncio.create_task(
                self._ws_loop(), name=f"sml_companion_ws_{self.host}"
            )

    async def async_stop_ws(self) -> None:
        """Stop the /ws push listener and close the socket."""
        self._closing = True
        self._connected = False
        if self._ws is not None and not self._ws.closed:
            await self._ws.close()
        self._ws = None
        if self._ws_task is not None and not self._ws_task.done():
            self._ws_task.cancel()
            try:
                await self._ws_task
            except asyncio.CancelledError:
                _LOGGER.debug("Companion WS listener task cancelled")
        self._ws_task = None

    async def _ws_loop(self) -> None:
        backoff = 2.0
        while not self._closing:
            try:
                async with self._session.ws_connect(
                    self._ws_url,
                    headers=self._headers(),
                    heartbeat=30.0,
                    max_msg_size=MAX_WS_FRAME_BYTES,
                ) as ws:
                    self._ws = ws
                    self._connected = True
                    backoff = 2.0
                    _LOGGER.debug(
                        "Connected Companion WS to %s:%s", self.host, self.port
                    )
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            try:
                                event = json.loads(msg.data)
                            except json.JSONDecodeError:
                                continue
                            if isinstance(event, dict) and self._on_event is not None:
                                self._on_event(event)
                        elif msg.type in (
                            aiohttp.WSMsgType.CLOSED,
                            aiohttp.WSMsgType.ERROR,
                        ):
                            break
            except asyncio.CancelledError:
                break
            except (aiohttp.ClientError, TimeoutError, OSError) as err:
                _LOGGER.debug("Companion WS %s reconnecting after: %s", self.host, err)
            finally:
                self._connected = False
                self._ws = None
            if not self._closing:
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2.0, 60.0)
