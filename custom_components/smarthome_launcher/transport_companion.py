"""Local push REST + WebSocket client for Smart Home Launcher Companion (:8765)."""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import logging
from collections.abc import Callable
from typing import Any

import aiohttp

from .const import DEFAULT_COMPANION_PORT, DEFAULT_REQUEST_TIMEOUT, MAX_WS_FRAME_BYTES
from .exceptions import (
    CannotConnect,
    CommandTimeout,
    InvalidAuth,
    PairingFailed,
    PrivilegedActionDisabled,
)

_LOGGER = logging.getLogger(__name__)
_POLICY_403_MARKERS = (
    "kill_switch_active",
    "approval_required",
    "telegram_approval_required",
    "policy_denied",
)


def _raise_for_403(body_text: str) -> None:
    """Surface Tier 2 approval/kill-switch 403s cleanly instead of swallowing them."""
    lower = body_text.lower()
    if any(tok in lower for tok in _POLICY_403_MARKERS):
        reason = body_text[:180]
        try:
            parsed = json.loads(body_text)
            if isinstance(parsed, dict):
                err = parsed.get("error") or parsed.get("status")
                if parsed.get("telegram_approval_required") and not err:
                    err = "approval_required"
                if err:
                    reason = str(err)
        except json.JSONDecodeError:
            _LOGGER.debug("Non-JSON 403 body from Companion: %s", body_text[:80])
        raise PrivilegedActionDisabled(f"Companion action blocked ({reason})")
    raise InvalidAuth("Companion token rejected")


def _extract_payload(data: Any) -> Any:
    return data["payload"] if isinstance(data, dict) and "channel" in data and "payload" in data else data


def _extract_list(data: Any, key: str) -> list[dict[str, Any]]:
    payload = _extract_payload(data)
    if isinstance(payload, list):
        return [i for i in payload if isinstance(i, dict)]
    if isinstance(payload, dict):
        items = payload.get(key) or payload.get("items") or []
        return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []
    return []


def _approved_body(base: dict[str, Any], telegram_approved: bool) -> dict[str, Any]:
    if telegram_approved:
        base["telegram_approved"] = True
    return base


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
        return f"{'https' if self.use_tls else 'http'}://{self.host}:{self.port}"

    @property
    def _ws_url(self) -> str:
        token_q = f"?token={self.token}" if self.token else ""
        return f"{'wss' if self.use_tls else 'ws'}://{self.host}:{self.port}/ws{token_q}"

    def _headers(self, *, telegram_approved: bool = False) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if telegram_approved:
            headers["X-Telegram-Approved"] = "true"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        raw_bytes: bytes | None = None,
        timeout: float = DEFAULT_REQUEST_TIMEOUT,
        auth_required: bool = True,
        telegram_approved: bool = False,
    ) -> Any:
        url = f"{self._base_url}{path}"
        headers = self._headers(telegram_approved=telegram_approved) if auth_required else {"Accept": "application/json"}
        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
                data=raw_bytes,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status == 401:
                    raise InvalidAuth("Companion token rejected")
                if resp.status == 403:
                    _raise_for_403(await resp.text())
                if raw_bytes is None and resp.content_type.startswith("image/"):
                    if resp.status >= 400:
                        raise CannotConnect(f"Screenshot HTTP {resp.status}")
                    return await resp.read()
                if resp.status == 404:
                    return None
                text = await resp.text()
                if resp.status >= 400:
                    raise CannotConnect(f"HTTP {resp.status}: {text[:160]}")
                return json.loads(text) if text else {}
        except (InvalidAuth, PrivilegedActionDisabled, CannotConnect):
            raise
        except TimeoutError as err:
            raise CommandTimeout(f"Companion timeout on {path}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(f"Companion unreachable at {url}: {err}") from err
        except json.JSONDecodeError as err:
            raise CannotConnect(f"Invalid JSON from Companion {path}") from err

    async def _req_dict(self, method: str, path: str, default: dict[str, Any] | None = None, **kw: Any) -> dict[str, Any]:
        data = await self._request(method, path, **kw)
        return data if isinstance(data, dict) else (default if default is not None else {})

    async def _raw_file_op(
        self, method: str, device_path: str, payload: bytes | None = None
    ) -> Any:
        headers = self._headers()
        if payload is not None:
            headers["Content-Type"] = "application/octet-stream"
        label = "upload" if payload is not None else "download"
        try:
            fn = self._session.post if method == "POST" else self._session.get
            kw: dict[str, Any] = {"params": {"path": device_path}, "headers": headers, "timeout": aiohttp.ClientTimeout(total=60)}
            if payload is not None:
                kw["data"] = payload
            async with fn(f"{self._base_url}/api/v1/files", **kw) as resp:
                if resp.status == 401:
                    raise InvalidAuth("Companion token rejected")
                if resp.status == 403:
                    _raise_for_403(await resp.text())
                if resp.status >= 400:
                    raise CannotConnect(f"File {label} failed: HTTP {resp.status}")
                if payload is None:
                    return await resp.read()
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {"ok": True}
        except (InvalidAuth, PrivilegedActionDisabled):
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"File {label} failed: {err}") from err

    async def async_get_info(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/info", auth_required=False)
    async def async_provision_ha(self, payload: dict[str, Any]) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/ha/provision", json_body=payload)
    async def async_deprovision_ha(self) -> None: await self._request("POST", "/api/v1/ha/deprovision", json_body={})
    async def async_get_vitals(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/vitals")
    async def list_apps(self) -> list[dict[str, Any]]: return await self.async_get_apps()
    async def async_launch_app(self, package_name: str) -> None: await self._request("POST", "/api/v1/apps/launch", json_body={"package": package_name})
    async def launch_app(self, target: str) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/apps/launch", {"ok": True, "target": target}, json_body={"package": target, "target": target})
    async def async_uninstall_app(self, package_name: str) -> None: await self._request("POST", "/api/v1/apps/uninstall", json_body={"package": package_name})
    async def async_stop_process(self, package_name: str) -> None: await self._request("POST", "/api/v1/processes/stop", json_body={"package": package_name})
    async def async_send_text(self, text: str) -> None: await self._request("POST", "/api/v1/remote/text", json_body={"text": text})
    async def async_send_pointer(self, payload: dict[str, Any]) -> None: await self._request("POST", "/api/v1/remote/pointer", json_body=payload)
    async def async_media_command(self, action: str, **extra: Any) -> None: await self._request("POST", "/api/v1/media/command", json_body={"action": action, **extra})

    async def async_pair(
        self, *, pin: str | None = None, secret: str | None = None, device_name: str = "Home Assistant"
    ) -> str:
        """Pair with the Companion server and return the Bearer token."""
        body: dict[str, Any] = {"device_name": device_name}
        if pin:
            body["pin"] = pin.strip()
        if secret:
            body["secret"] = secret.strip()
        try:
            data = await self._request("POST", "/api/v1/pair", json_body=body, auth_required=False)
        except (InvalidAuth, CannotConnect) as err:
            raise PairingFailed(f"Companion pairing failed: {err}") from err
        token = str((data or {}).get("token") or "").strip()
        if not token:
            raise PairingFailed("Companion pairing response missing token")
        self.token = token
        return token

    async def async_get_apps(self) -> list[dict[str, Any]]:
        data = await self._request("GET", "/api/v1/apps")
        if isinstance(data, dict):
            apps = data.get("apps", [])
            return apps if isinstance(apps, list) else []
        return data if isinstance(data, list) else []

    async def async_send_key(self, key: str) -> None:
        if self.connected and self._ws is not None:
            await self._ws.send_json({"type": "key", "key": key})
            return
        await self._request("POST", "/api/v1/remote/key", json_body={"key": key})

    async def async_get_screenshot(self) -> bytes | None:
        """Capture an on-demand PNG screenshot via Companion."""
        try:
            async with self._session.get(
                f"{self._base_url}/api/v1/screenshot",
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=DEFAULT_REQUEST_TIMEOUT),
            ) as resp:
                if resp.status == 401:
                    raise InvalidAuth("Companion token rejected")
                if resp.status == 403:
                    _raise_for_403(await resp.text())
                return None if resp.status >= 400 else await resp.read()
        except (InvalidAuth, PrivilegedActionDisabled):
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"Screenshot failed: {err}") from err

    # --- Desktop Companion v2 / remote-control-v2 contract ---

    async def fetch_remote_screenshot(self) -> bytes | None:
        """Fetch a desktop screenshot from /api/v1/remote/screenshot."""
        data = await self._request("GET", "/api/v1/remote/screenshot")
        if isinstance(data, bytes):
            return data
        payload = _extract_payload(data)
        if isinstance(payload, dict) and payload.get("dataBase64"):
            try:
                return base64.b64decode(str(payload["dataBase64"]))
            except (ValueError, binascii.Error) as err:
                raise CannotConnect(f"Invalid base64 screenshot payload: {err}") from err
        return None

    async def send_remote_input(
        self, action: str, params: dict[str, Any] | None = None, *, telegram_approved: bool = False
    ) -> dict[str, Any]:
        """Forward mouse/keyboard/shortcut input to /api/v1/remote/input."""
        body = _approved_body({"kind": action, "action": action, **(params or {})}, telegram_approved)
        return await self._req_dict(
            "POST", "/api/v1/remote/input", {"ok": True}, json_body=body, telegram_approved=telegram_approved
        )

    async def list_windows(self) -> list[dict[str, Any]]:
        """List open desktop windows."""
        return _extract_list(await self._request("GET", "/api/v1/remote/windows"), "windows")

    async def window_action(
        self,
        action: str,
        target: str | None = None,
        x: int | None = None,
        y: int | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> dict[str, Any]:
        """Manipulate a desktop window (focus, minimize, maximize, close, move, resize)."""
        body: dict[str, Any] = {"action": action}
        for key, val in (("target", target), ("id", target), ("x", x), ("y", y), ("width", width), ("height", height)):
            if val is not None:
                body[key] = val
        return await self._req_dict("POST", "/api/v1/remote/windows", {"ok": True}, json_body=body)

    async def list_processes(self) -> list[dict[str, Any]]:
        """List running desktop processes."""
        return _extract_list(await self._request("GET", "/api/v1/remote/processes"), "processes")

    async def kill_process(
        self, pid: int, force: bool = False, *, telegram_approved: bool = False
    ) -> dict[str, Any]:
        """Terminate a desktop process by PID (Tier 2 gated)."""
        body = _approved_body({"pid": int(pid), "force": bool(force)}, telegram_approved)
        return await self._req_dict(
            "DELETE", "/api/v1/remote/processes", {"ok": True}, json_body=body, telegram_approved=telegram_approved
        )

    async def file_list(self, path: str) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/remote/files", params={"op": "list", "path": path})
    async def file_read(self, path: str) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/remote/files", params={"op": "read", "path": path})
    async def get_clipboard(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/remote/clipboard")
    async def set_clipboard(self, text: str) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/remote/clipboard", {"ok": True}, json_body={"action": "set", "text": text})
    async def send_notification(self, title: str, message: str) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/remote/notify", {"ok": True}, json_body={"title": title, "body": message, "message": message})
    async def fetch_policy(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/remote/policy")
    async def update_policy(self, patch: dict[str, Any]) -> dict[str, Any]: return await self._req_dict("PUT", "/api/v1/remote/policy", json_body=patch)
    async def fetch_audit_log(self) -> list[dict[str, Any]]: return _extract_list(await self._request("GET", "/api/v1/remote/audit"), "audit")

    async def file_write(
        self, path: str, content: str, overwrite: bool = True, *, telegram_approved: bool = False
    ) -> dict[str, Any]:
        body = _approved_body({"op": "write", "path": path, "content": content, "overwrite": bool(overwrite)}, telegram_approved)
        return await self._req_dict("POST", "/api/v1/remote/files", {"ok": True}, json_body=body, telegram_approved=telegram_approved)

    async def file_delete(self, path: str, *, telegram_approved: bool = False) -> dict[str, Any]:
        body = _approved_body({"op": "delete", "path": path}, telegram_approved)
        return await self._req_dict("DELETE", "/api/v1/remote/files", {"ok": True}, json_body=body, telegram_approved=telegram_approved)

    async def run_shell(
        self,
        command: str,
        shell: str = "powershell",
        timeout_seconds: int = 30,
        telegram_approved: bool = False,
    ) -> dict[str, Any]:
        """Run a shell or PowerShell command on the remote desktop (Tier 2 gated)."""
        bounded = max(1, min(int(timeout_seconds), 600))
        body = {"command": command, "shell": shell, "timeoutSeconds": bounded, "telegram_approved": bool(telegram_approved)}
        return await self._req_dict("POST", "/api/v1/remote/shell", json_body=body, timeout=float(bounded + 5), telegram_approved=telegram_approved)

    async def system_action(
        self, action: str, params: dict[str, Any] | None = None, telegram_approved: bool = False
    ) -> dict[str, Any]:
        """Execute a desktop system action (lock, sleep, display_off, mute, etc.)."""
        body = _approved_body(dict(params or {}), telegram_approved)
        return await self._req_dict("POST", f"/api/v1/system/{action.strip('/')}", {"ok": True}, json_body=body, telegram_approved=telegram_approved)

    # --- Legacy Android Companion endpoints ---

    async def async_get_updates(self) -> list[dict[str, Any]]:
        data = await self._request("GET", "/api/v1/updates")
        if isinstance(data, dict):
            items = data.get("updates") or data.get("items") or []
            return items if isinstance(items, list) else []
        return data if isinstance(data, list) else []

    async def async_check_updates(self) -> None: await self._request("POST", "/api/v1/updates/check", json_body={})
    async def async_update_all(self) -> dict[str, Any]: return await self.async_install_update("all")
    async def async_set_tweak(self, key: str, value: Any) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/tweaks", json_body={"key": key, "value": value})
    async def async_shell(self, command: str) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/shell", json_body={"command": command}, timeout=30)
    async def async_download_file(self, device_path: str) -> bytes: return await self._raw_file_op("GET", device_path)
    async def async_upload_file(self, device_path: str, payload: bytes) -> dict[str, Any]: return await self._raw_file_op("POST", device_path, payload)
    async def async_learn_sendevent(self, duration_s: int = 8) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/learn_sendevent", json_body={"duration_s": max(2, min(int(duration_s), 15))}, timeout=30)
    async def async_get_settings_snapshot(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/settings/snapshot")
    async def async_apply_settings_patch(self, patch: dict[str, Any]) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/settings/patch", json_body={"patch": patch})
    async def async_get_settings_schema(self) -> dict[str, Any]: return await self._req_dict("GET", "/api/v1/settings/schema")
    async def async_mutate_setting(self, mutation: dict[str, Any]) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/settings/mutate", json_body=mutation)
    async def async_export_backup(self) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/backup/export", json_body={}, timeout=60)
    async def async_restore_backup(self, payload: dict[str, Any]) -> dict[str, Any]: return await self._req_dict("POST", "/api/v1/backup/restore", json_body=payload, timeout=60)

    # --- TCL TV native controls ---

    async def async_get_tcl_state(self) -> dict[str, Any]:
        return await self._req_dict("GET", "/api/v1/tv/tcl/state")

    async def async_set_tcl_audio_only(self, enabled: bool | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {} if enabled is None else {"enabled": bool(enabled)}
        return await self._req_dict("POST", "/api/v1/tv/tcl/audio_only", json_body=body)

    async def async_set_tcl_audio_output(self, output: str) -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/tv/tcl/audio_output", json_body={"output": str(output)})

    async def async_open_tcl_settings(self, section: str = "main") -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/tv/tcl/settings", json_body={"section": str(section)})

    async def async_get_tcl_audit(self) -> dict[str, Any]:
        return await self._req_dict("GET", "/api/v1/tv/tcl/audit")

    async def async_apply_tcl_optimization(self, item_id: str = "all") -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/tv/tcl/optimize", json_body={"id": str(item_id)})

    async def async_mesh_activity(self) -> dict[str, Any]:
        return await self._req_dict("GET", "/api/v1/mesh/activity")

    async def async_mesh_connect_command(self, command: dict[str, Any]) -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/mesh/connect", json_body=command)

    async def async_mesh_handoff(self, envelope: dict[str, Any]) -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/mesh/handoff", json_body=envelope)

    async def async_mesh_file_drop(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/mesh/file", json_body=payload, timeout=30)

    async def async_install_update(self, item_id: str, version: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"id": item_id, **({"version": version} if version else {})}
        return await self._req_dict("POST", "/api/v1/updates/install", json_body=body, timeout=60)

    async def async_debloat_package(self, package_name: str, *, undo: bool = False) -> dict[str, Any]:
        return await self._req_dict("POST", "/api/v1/debloat/undo" if undo else "/api/v1/debloat/apply", json_body={"packages": [package_name]})

    async def async_install_apk_from_url(self, url: str) -> dict[str, Any]:
        if url.startswith(("http://", "https://")):
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=120)) as dl:
                dl.raise_for_status()
                apk_bytes = await dl.read()
            headers = {**self._headers(), "Content-Type": "application/vnd.android.package-archive"}
            async with self._session.post(f"{self._base_url}/api/v1/install", data=apk_bytes, headers=headers, timeout=aiohttp.ClientTimeout(total=120)) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {}
        return await self._req_dict("POST", "/api/v1/install/from_path", json_body={"path": url}, timeout=120)

    async def async_start_ws(self) -> None:
        if not self.token:
            return
        self._closing = False
        if self._ws_task is None or self._ws_task.done():
            self._ws_task = asyncio.create_task(self._ws_loop(), name=f"sml_companion_ws_{self.host}")

    async def async_stop_ws(self) -> None:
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
                    self._ws_url, headers=self._headers(), heartbeat=30.0, max_msg_size=MAX_WS_FRAME_BYTES
                ) as ws:
                    self._ws = ws
                    self._connected = True
                    backoff = 2.0
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            try:
                                event = json.loads(msg.data)
                            except json.JSONDecodeError:
                                continue
                            if isinstance(event, dict) and self._on_event is not None:
                                self._on_event(event)
                        elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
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
