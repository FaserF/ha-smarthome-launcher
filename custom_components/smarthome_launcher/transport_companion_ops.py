"""Desktop Companion v2 & legacy file/APK/backup operations mixin for CompanionClient."""

from __future__ import annotations

import base64
import binascii
from typing import Any

import aiohttp

from .const import DEFAULT_REQUEST_TIMEOUT
from .exceptions import CannotConnect, InvalidAuth, PrivilegedActionDisabled

_POLICY_403_MARKERS = (
    "kill_switch_active",
    "approval_required",
    "telegram_approval_required",
    "policy_denied",
)


def _extract_payload(data: Any) -> Any:
    if isinstance(data, dict) and "channel" in data and "payload" in data:
        return data["payload"]
    return data


def _extract_list(data: Any, key: str) -> list[dict[str, Any]]:
    payload = _extract_payload(data)
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        items = payload.get(key) or payload.get("items") or []
        return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []
    return []


class CompanionOpsMixin:
    """Mixin providing Desktop Companion v2 and file/shell/APK/backup operations."""

    _session: aiohttp.ClientSession
    _base_url: str

    def _headers(self, *, telegram_approved: bool = False) -> dict[str, str]: ...
    async def _request(self, method: str, path: str, **kwargs: Any) -> Any: ...
    def _handle_403(self, body_text: str) -> None: ...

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
        self,
        action: str,
        params: dict[str, Any] | None = None,
        *,
        telegram_approved: bool = False,
    ) -> dict[str, Any]:
        """Forward mouse/keyboard/shortcut input to /api/v1/remote/input."""
        body: dict[str, Any] = {"kind": action, "action": action, **dict(params or {})}
        if telegram_approved:
            body["telegram_approved"] = True
        data = await self._request(
            "POST", "/api/v1/remote/input", json_body=body, telegram_approved=telegram_approved
        )
        return data if isinstance(data, dict) else {"ok": True}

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
        for key, val in (
            ("target", target),
            ("id", target),
            ("x", x),
            ("y", y),
            ("width", width),
            ("height", height),
        ):
            if val is not None:
                body[key] = val
        data = await self._request("POST", "/api/v1/remote/windows", json_body=body)
        return data if isinstance(data, dict) else {"ok": True}

    async def list_processes(self) -> list[dict[str, Any]]:
        """List running desktop processes."""
        return _extract_list(await self._request("GET", "/api/v1/remote/processes"), "processes")

    async def kill_process(
        self, pid: int, force: bool = False, *, telegram_approved: bool = False
    ) -> dict[str, Any]:
        """Terminate a desktop process by PID (Tier 2 gated)."""
        body: dict[str, Any] = {"pid": int(pid), "force": bool(force)}
        if telegram_approved:
            body["telegram_approved"] = True
        data = await self._request(
            "DELETE", "/api/v1/remote/processes", json_body=body, telegram_approved=telegram_approved
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def file_list(self, path: str) -> dict[str, Any]:
        data = await self._request("GET", "/api/v1/remote/files", params={"op": "list", "path": path})
        return data if isinstance(data, dict) else {}

    async def file_read(self, path: str) -> dict[str, Any]:
        data = await self._request("GET", "/api/v1/remote/files", params={"op": "read", "path": path})
        return data if isinstance(data, dict) else {}

    async def file_write(
        self,
        path: str,
        content: str,
        overwrite: bool = True,
        *,
        telegram_approved: bool = False,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"op": "write", "path": path, "content": content, "overwrite": bool(overwrite)}
        if telegram_approved:
            body["telegram_approved"] = True
        data = await self._request(
            "POST", "/api/v1/remote/files", json_body=body, telegram_approved=telegram_approved
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def file_delete(self, path: str, *, telegram_approved: bool = False) -> dict[str, Any]:
        body: dict[str, Any] = {"op": "delete", "path": path}
        if telegram_approved:
            body["telegram_approved"] = True
        data = await self._request(
            "DELETE", "/api/v1/remote/files", json_body=body, telegram_approved=telegram_approved
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def run_shell(
        self,
        command: str,
        shell: str = "powershell",
        timeout_seconds: int = 30,
        telegram_approved: bool = False,
    ) -> dict[str, Any]:
        """Run a shell or PowerShell command on the remote desktop (Tier 2 gated)."""
        bounded = max(1, min(int(timeout_seconds), 600))
        body: dict[str, Any] = {
            "command": command,
            "shell": shell,
            "timeoutSeconds": bounded,
            "telegram_approved": bool(telegram_approved),
        }
        data = await self._request(
            "POST",
            "/api/v1/remote/shell",
            json_body=body,
            timeout=float(bounded + 5),
            telegram_approved=telegram_approved,
        )
        return data if isinstance(data, dict) else {}

    async def get_clipboard(self) -> dict[str, Any]:
        data = await self._request("GET", "/api/v1/remote/clipboard")
        return data if isinstance(data, dict) else {}

    async def set_clipboard(self, text: str) -> dict[str, Any]:
        data = await self._request(
            "POST", "/api/v1/remote/clipboard", json_body={"action": "set", "text": text}
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def send_notification(self, title: str, message: str) -> dict[str, Any]:
        """Display a native Windows Toast notification via Companion v2."""
        data = await self._request(
            "POST",
            "/api/v1/remote/notify",
            json_body={"title": title, "body": message, "message": message},
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def system_action(
        self,
        action: str,
        params: dict[str, Any] | None = None,
        telegram_approved: bool = False,
    ) -> dict[str, Any]:
        """Execute a desktop system action (lock, sleep, display_off, mute, etc.)."""
        body: dict[str, Any] = dict(params or {})
        if telegram_approved:
            body["telegram_approved"] = True
        data = await self._request(
            "POST",
            f"/api/v1/system/{action.strip('/')}",
            json_body=body,
            telegram_approved=telegram_approved,
        )
        return data if isinstance(data, dict) else {"ok": True}

    async def fetch_policy(self) -> dict[str, Any]:
        data = await self._request("GET", "/api/v1/remote/policy")
        return data if isinstance(data, dict) else {}

    async def update_policy(self, patch: dict[str, Any]) -> dict[str, Any]:
        data = await self._request("PUT", "/api/v1/remote/policy", json_body=patch)
        return data if isinstance(data, dict) else {}

    async def fetch_audit_log(self) -> list[dict[str, Any]]:
        return _extract_list(await self._request("GET", "/api/v1/remote/audit"), "audit")

    # --- Legacy Android APK, file transfer, shell, settings & backup ---

    async def async_install_apk_from_url(self, url: str) -> dict[str, Any]:
        if url.startswith(("http://", "https://")):
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=120)) as dl:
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
        data = await self._request("POST", "/api/v1/shell", json_body={"command": command}, timeout=30)
        return data if isinstance(data, dict) else {}

    async def async_download_file(self, device_path: str) -> bytes:
        try:
            async with self._session.get(
                f"{self._base_url}/api/v1/files",
                params={"path": device_path},
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=max(60, DEFAULT_REQUEST_TIMEOUT)),
            ) as resp:
                if resp.status == 401:
                    raise InvalidAuth("Companion token rejected")
                if resp.status == 403:
                    self._handle_403(await resp.text())
                if resp.status >= 400:
                    raise CannotConnect(f"File download failed: HTTP {resp.status}")
                return await resp.read()
        except (InvalidAuth, PrivilegedActionDisabled):
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"File download failed: {err}") from err

    async def async_upload_file(self, device_path: str, payload: bytes) -> dict[str, Any]:
        headers = self._headers()
        headers["Content-Type"] = "application/octet-stream"
        try:
            async with self._session.post(
                f"{self._base_url}/api/v1/files",
                params={"path": device_path},
                data=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=max(60, DEFAULT_REQUEST_TIMEOUT)),
            ) as resp:
                if resp.status == 401:
                    raise InvalidAuth("Companion token rejected")
                if resp.status == 403:
                    self._handle_403(await resp.text())
                if resp.status >= 400:
                    raise CannotConnect(f"File upload failed: HTTP {resp.status}")
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {"ok": True}
        except (InvalidAuth, PrivilegedActionDisabled):
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"File upload failed: {err}") from err

    async def async_learn_sendevent(self, duration_s: int = 8) -> dict[str, Any]:
        data = await self._request(
            "POST",
            "/api/v1/learn_sendevent",
            json_body={"duration_s": max(2, min(int(duration_s), 15))},
            timeout=30,
        )
        return data if isinstance(data, dict) else {}

    async def async_get_settings_snapshot(self) -> dict[str, Any]:
        data = await self._request("GET", "/api/v1/settings/snapshot")
        return data if isinstance(data, dict) else {}

    async def async_apply_settings_patch(self, patch: dict[str, Any]) -> dict[str, Any]:
        data = await self._request("POST", "/api/v1/settings/patch", json_body={"patch": patch})
        return data if isinstance(data, dict) else {}

    async def async_export_backup(self) -> dict[str, Any]:
        data = await self._request("POST", "/api/v1/backup/export", json_body={}, timeout=60)
        return data if isinstance(data, dict) else {}

    async def async_restore_backup(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = await self._request("POST", "/api/v1/backup/restore", json_body=payload, timeout=60)
        return data if isinstance(data, dict) else {}
