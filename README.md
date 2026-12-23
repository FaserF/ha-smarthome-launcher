# Smart Home Launcher for Home Assistant

<!-- ha-marketplace:exclude-start -->
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12+-blue.svg)](https://www.home-assistant.io)
<!-- ha-marketplace:exclude-end -->

Native Home Assistant integration for **Smart Home Launcher** (`Android TV`, `Android Mobile/Tablet`, and `Windows Desktop`).

## Features

- **Replaces `androidtv` (ADB) & `androidtv_remote`**: Hybrid local-push transport (`Companion :8765` → `androidtvremote2` → `ADB TCP / Wireless Debugging`) with zero external `:5555` contention when Companion is active.
- **Dynamic Update Store `update.*` entities**: Exposes every installed/enabled updater on each device (built-in catalog, Morphe apps, custom sources, Windows Desktop `.exe`) with install progress and release notes. Automatically excludes mirrored `ha_fleet` updates to prevent loops.
- **Zero-Copy Auth & Bidirectional Sync**: One-step Config Flow PIN pairing provisions a scoped HA `RefreshToken` (auto-revoked on entry removal) and connects `smarthome_launcher/*` HA WebSocket APIs (with `flick_tv/*` compatibility aliases).
- **Native Ambilight & Wallpaper Sync**: Processes palette/segment frames over WebSocket, fires `smarthome_launcher_wallpaper_sync`, and drives user-configured `light.*` targets with darkness/media guards and lossless restore.
- **Generic Ambient Kiosk & Remote Cards + Lit 3 Panel**: Includes `smarthome-launcher-ambient-card`, `smarthome-launcher-remote-card`, and a full sidebar control panel.
- **Security by Default**: Raw `adb_command`, screenshot `camera`, APK sideload, uninstall, and debloat require explicit opt-in (`allow_privileged_actions`) per device.

<!-- ha-marketplace:exclude-start -->
## Installation

1. Add `https://github.com/FaserF/ha-smarthome-launcher` as a custom repository in HACS.
2. Install **Smart Home Launcher** and restart Home Assistant.
3. Add the integration via **Settings → Devices & Services → Add Integration** (or accept Zeroconf discovery).
<!-- ha-marketplace:exclude-end -->

## Configuration

See the integration **Options** flow to configure:
- Privileged ADB/device management toggle (default: off)
- Ambilight target lights, fallback light, minimum interval, and guard entities
- Generic briefing weather, warning, energy, calendar, media, and transit entities
- Sidebar panel visibility
- Opt-in MCP Server (`mcp_enabled`, `mcp_api_token`, `mcp_read_only`) at `/api/smarthome_launcher/mcp` — see [`docs/mcp.md`](docs/mcp.md)
- Opt-in MCP Server (`mcp_enabled`, `mcp_api_token`, `mcp_read_only`) at `/api/smarthome_launcher/mcp` — see [`docs/mcp.md`](docs/mcp.md)

## Removal

Removing a device entry automatically revokes the provisioned Home Assistant refresh token and restores any active Ambilight light states.
