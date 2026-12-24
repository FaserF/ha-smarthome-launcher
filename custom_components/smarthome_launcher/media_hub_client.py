"""Async HTTP client for Revera / Media Hub Add-on API (migrated from ha-revera)."""

from __future__ import annotations

from typing import Any

import aiohttp

from .exceptions import CannotConnect, InvalidAuth


class MediaHubApiClient:
    """Async REST client wrapping all Media Hub endpoints."""

    def __init__(
        self,
        host: str,
        port: int,
        session: aiohttp.ClientSession,
        api_key: str = "",
    ) -> None:
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.api_key = api_key
        self._session = session

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-Auth-Token"] = self.api_key
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                json=json_body,
                params=params,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status in (401, 403):
                    raise InvalidAuth(
                        f"Media Hub authentication failed ({resp.status})"
                    )
                if resp.status >= 400:
                    txt = await resp.text()
                    raise CannotConnect(f"HTTP {resp.status}: {txt[:200]}")
                data = await resp.json()
                return data if isinstance(data, dict) else {}
        except (InvalidAuth, CannotConnect):
            raise
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise CannotConnect(str(exc)) from exc

    async def get_status(self) -> dict[str, Any]:
        """Return Media Hub health and capabilities."""
        return await self._request("GET", "/api/v1/status")

    async def get_playback_state(self) -> dict[str, Any]:
        """Return current playback state and track metadata."""
        return await self._request("GET", "/api/v1/playback/state")

    async def send_command(self, action: str, **kwargs: Any) -> dict[str, Any]:
        """Send a playback command."""
        payload = {
            "action": action,
            **{k: v for k, v in kwargs.items() if v is not None},
        }
        return await self._request(
            "POST", "/api/v1/playback/command", json_body=payload
        )

    async def list_extensions(self) -> dict[str, Any]:
        """List installed Media Hub extensions."""
        return await self._request("GET", "/api/v1/extensions")

    async def install_extension(
        self, *, ext_id: str | None = None, url: str | None = None
    ) -> dict[str, Any]:
        """Install a Media Hub extension by ID or URL."""
        return await self._request(
            "POST", "/api/v1/extensions/install", json_body={"id": ext_id, "url": url}
        )

    async def check_extension_updates(self) -> dict[str, Any]:
        """Check all configured Media Hub extension repositories for updates."""
        return await self._request("POST", "/api/v1/extensions/check-updates")

    async def update_all_extensions(self) -> dict[str, Any]:
        """Apply all non-escalating pending Media Hub extension updates."""
        return await self._request("POST", "/api/v1/extensions/update-all")

    async def approve_extension_update(self, ext_id: str) -> dict[str, Any]:
        """Approve and install a pending update for a Media Hub extension."""
        return await self._request(
            "POST", f"/api/v1/extensions/{ext_id}/approve-update"
        )

    async def toggle_extension(self, ext_id: str, enabled: bool) -> dict[str, Any]:
        """Enable or disable a Media Hub extension."""
        flag = "true" if enabled else "false"
        return await self._request(
            "POST", f"/api/v1/extensions/{ext_id}/toggle?enabled={flag}"
        )

    async def uninstall_extension(self, ext_id: str) -> dict[str, Any]:
        """Uninstall a Media Hub extension."""
        return await self._request("DELETE", f"/api/v1/extensions/{ext_id}")

    async def get_library(self, section: str = "playlists") -> dict[str, Any]:
        """Fetch library section (playlists, liked, etc.)."""
        return await self._request(
            "GET", "/api/v1/library", params={"section": section}
        )

    async def search(self, query: str, limit: int = 20) -> dict[str, Any]:
        """Search Media Hub catalog."""
        return await self._request(
            "GET", "/api/v1/search", params={"q": query, "limit": limit}
        )

    async def get_cast_devices(self) -> list[dict[str, Any]]:
        """List Cast target devices exposed by Media Hub."""
        res = await self._request("GET", "/api/v1/cast/devices")
        return list(res.get("devices") or [])

    async def get_handoff_targets(self) -> dict[str, Any]:
        """List deduplicated universal handoff targets and device groups."""
        return await self._request("GET", "/api/v1/handoff/targets")

    async def send_handoff(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Dispatch a universal handoff payload to one or more targets."""
        return await self._request("POST", "/api/v1/handoff", json_body=payload)

    async def control_handoff(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send a playback or session control command for an active handoff."""
        return await self._request(
            "POST", "/api/v1/handoff/control", json_body=payload
        )

    async def pull_handoff(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Request Pull-to-Here transfer from another active device."""
        return await self._request("POST", "/api/v1/handoff/pull", json_body=payload)

    async def report_proximity(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Report a user room/proximity transition for handoff suggestions."""
        return await self._request(
            "POST", "/api/v1/handoff/proximity", json_body=payload
        )

    async def cast_play(self, device_id: str, title: str) -> dict[str, Any]:
        """Start casting the Media Hub audio stream to a Cast device."""
        return await self._request(
            "POST",
            "/api/v1/cast/play",
            json_body={"device_id": device_id, "title": title},
        )

    async def get_pass_qr(self) -> dict[str, Any]:
        """Fetch Media Hub pairing pass QR metadata."""
        return await self._request("GET", "/api/v1/pass/qr")

    async def resolve_audio(self, ident: str) -> dict[str, Any]:
        """Resolve an audio source URL for a track/URI."""
        return await self._request(
            "POST",
            "/api/v1/resolve/audio",
            json_body={"id": ident, "uri": ident},
        )

    async def create_together_room(self, name: str) -> dict[str, Any]:
        """Create a Listen Together room."""
        return await self._request(
            "POST", "/api/v1/together/rooms", json_body={"name": name}
        )

    async def join_together_room(self, room_id: str) -> dict[str, Any]:
        """Join an existing Listen Together room."""
        return await self._request("POST", f"/api/v1/together/rooms/{room_id}/join")

    async def export_m3u(self, name: str, tracks: list[Any]) -> dict[str, Any]:
        """Export tracks as an M3U playlist."""
        return await self._request(
            "POST",
            "/api/v1/catalog/export-m3u",
            json_body={"name": name, "tracks": tracks},
        )

    def stream_url(self, fmt: str = "flac") -> str:
        """Return live hub audio stream URL."""
        tok = f"&token={self.api_key}" if self.api_key else ""
        return f"{self.base_url}/api/v1/audio/stream?fmt={fmt}{tok}"


async def async_probe_media_hub_host(
    session: aiohttp.ClientSession,
    port: int = 8198,
    api_key: str = "",
    timeout: float = 0.5,
) -> str | None:
    """Probe candidate Media Hub hosts on TCP port and return first reachable."""
    import asyncio

    from .const import MEDIA_HUB_LOCAL_HOSTS

    _ = (session, api_key)
    for host in MEDIA_HUB_LOCAL_HOSTS:
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=timeout
            )
            writer.close()
            await writer.wait_closed()
            return host
        except (OSError, TimeoutError):
            continue
    return None


def read_local_media_hub_token(filename: str = ".api_token") -> str:
    """Read local add-on API token if running alongside the add-on."""
    from pathlib import Path

    for base in (Path("/config"), Path("/data"), Path("/share/media-hub")):
        candidate = base / filename
        if candidate.is_file():
            try:
                return candidate.read_text(encoding="utf-8").strip()
            except OSError:
                continue
    return ""
