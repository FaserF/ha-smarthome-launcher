<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=Smart%20Home%20Launcher&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=Native%20Home%20Assistant%20integration%20for%20Smart%20Home%20Launcher%20%26%20Revera%20Media%20Hub%20%E2%80%94%20replacin...&descAlignY=68&descSize=18" alt="Smart Home Launcher Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# Smart Home Launcher

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-smarthome-launcher/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-smarthome-launcher/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-smarthome-launcher/latest/smarthome_launcher.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-smarthome-launcher/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-smarthome-launcher?style=flat-square)](https://github.com/FaserF/ha-smarthome-launcher/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-smarthome-launcher.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-smarthome-launcher&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smarthome_launcher)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-smarthome-launcher/)
<!-- ha-marketplace:exclude-end -->

Native Home Assistant integration for Smart Home Launcher & Revera Media Hub — replacing Android TV ADB, Remote & ha-revera.

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-smarthome-launcher/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-smarthome-launcher/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Website, Live Demo & Documentation

> Explore the website & interactive documentation at **[https://faserf.github.io/ha-smarthome-launcher/](https://faserf.github.io/ha-smarthome-launcher/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[📦 Installation](https://faserf.github.io/ha-smarthome-launcher/installation/) · [⚙️ Configuration](https://faserf.github.io/ha-smarthome-launcher/configuration/) · [🛠️ Troubleshooting](https://faserf.github.io/ha-smarthome-launcher/troubleshooting/) · [🧪 Development](https://faserf.github.io/ha-smarthome-launcher/development/) · [🛡️ Security](https://faserf.github.io/ha-smarthome-launcher/security/) · [📄 Mcp](https://faserf.github.io/ha-smarthome-launcher/mcp/) · [📄 Media Hub](https://faserf.github.io/ha-smarthome-launcher/media-hub/)
<!-- readme:docs-end -->

<!-- readme:custom-start -->
## ✨ Features

- **Replaces `androidtv` (ADB) & `androidtv_remote`**: Hybrid local-push transport (`Companion :8765` → `androidtvremote2` → `ADB TCP / Wireless Debugging`) with zero external `:5555` contention when Companion is active.
- **Dynamic Update Store (`update.*`)**: Exposes every installed/enabled updater on each device (built-in catalog, Morphe apps, custom sources, Windows Desktop `.exe`) with live progress and release notes. Automatically filters out mirrored `ha_fleet` updates to prevent loops.
- **Zero-Copy Auth & Bidirectional Sync**: One-step Config Flow PIN pairing provisions a scoped HA `RefreshToken` (auto-revoked on entry removal) and exposes `smarthome_launcher/*` HA WebSocket APIs (plus `flick_tv/*` compatibility aliases).
- **Native Ambilight & Wallpaper Sync**: Processes palette/segment frames over WebSocket, fires `smarthome_launcher_wallpaper_sync`, and drives configured `light.*` targets with darkness/media guards and lossless state restore.
- **Built-in Media Hub & Companion (replaces `FaserF/ha-revera`)**: Full HTTP/WS API client, webhook companion relay, `media_source` browser, 9 entities (`media_player`, 3 `sensor`, `binary_sensor`, `switch`, 2 `select`, `number`), and 6 services. Plugin management has moved to **SmartHome Launcher Store** (`faserf-app://store` · [Official Plugins Repository](https://github.com/FaserF/smarthome-launcher/tree/main/plugins)); legacy `revera_extensions/index.json` stays hosted here for compatibility.
- **Generic Ambient Kiosk & Remote Cards + Lit 3 Panel**: Ships `smarthome-launcher-ambient-card`, `smarthome-launcher-remote-card`, and a full sidebar control panel.
- **Opt-In MCP Server**: Exposes `/api/smarthome_launcher/mcp` (`mcp_enabled`, `mcp_api_token`, `mcp_read_only`) powered by centralized `faserf-ha-templates`.
- **Security by Default**: Raw `adb_command`, screenshot `camera`, APK sideload, uninstall, and package debloat require explicit per-device opt-in (`allow_privileged_actions`).
<!-- readme:custom-end -->

<!-- readme:auto-start -->

## 🏗️ Architecture Overview

Unified local-push Home Assistant integration built on centralized **`faserf-ha-templates` (`v8.6.0`)** with modular transports, dynamic update entities, Media Hub coordinator, and Lit 3 frontend bundles.

- **Type:** `ha-integration` (`device`, `local_push`)
- **Repository:** `https://github.com/FaserF/ha-smarthome-launcher`
- **HA Domain:** `smarthome_launcher` (`2026.12.0+`)
- **Quality Scale:** `platinum`

## 📋 Prerequisites

- Home Assistant `2026.12.0+`
- Home Assistant Marketplace (fka HACS) recommended, or manual installation
- Network access to Smart Home Launcher Companion (`:8765`), Android TV Remote v2, ADB, or Revera Media Hub (`:8198`)

## 🚀 Quickstart

1. Install **Smart Home Launcher** via Home Assistant Marketplace (or extract `smarthome_launcher.zip` into `/config/custom_components/smarthome_launcher/`).
2. Restart Home Assistant.
3. Open **Settings → Devices & Services → Add Integration → Smart Home Launcher** and pick your setup mode (`Companion`, `Android TV Remote v2`, `ADB`, `Media Hub`, or `Media Hub Companion`).

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `host` | `config` | `string` | Device or Media Hub IP / hostname |
| `port` | `config` | `int` | Companion (`8765`), Media Hub (`8198`), or ADB port |
| `api_key` | `config:media_hub` | `password` | Media Hub `X-Auth-Token` (auto-detected if local) |
| `allow_privileged_actions` | `options` | `bool` | Opt-in gate for ADB shell, camera, sideload, uninstall, debloat |
| `parent_pin` | `options` | `password` | Optional parental control PIN |
| `panel_enabled` | `options` | `bool` | Show/hide the sidebar control panel |
| `scan_interval` | `options` | `int` | Fallback polling interval in seconds (`10–300`) |
| `audio_format` | `options` | `select` | Media Hub audio stream format (`flac`, `mp3`, `pcm`) |
| `ambilight_enabled` | `options` | `bool` | Enable native Ambilight & wallpaper light sync |
| `mcp_enabled` | `options` | `bool` | Enable opt-in `/api/smarthome_launcher/mcp` server |

## 🔌 Services & Endpoints

- **Launcher Services:** `adb_command`, `launch_app`, `stop_process`, `install_apk`, `uninstall_app`, `set_tweak`, `debloat_package`, `open_camera`, `send_notification`, `send_text`, `send_pointer`, `push_wallpapers`, `sync_settings`, `backup_config`, `get_briefing_context`
- **Media Hub Services:** `play_uri`, `play_deep_link`, `install_extension`, `create_together_session`, `join_together_session`, `transfer_playlist`
- **WebSocket API:** `smarthome_launcher/*` (with `flick_tv/*` deprecation alias)

## 🔗 Automatic FaserF Ecosystem Connectors

| Connector | Protocol | Integration |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Centralized `faserf-ha-templates` (`logging_base`, `config_flow_base`, `ha_sentinel_discovery`, `mcp_server_base`) |
| **Revera Media Hub Add-on** | `http/ws` | Built-in `hassio` + `_revera-hub._tcp.local.` discovery & companion webhook |
| **HA Sentinel** | `native` | Auto-registered via `ha_sentinel_discovery` |

## 🛠️ Troubleshooting

- `cannot_connect`: Verify target host/port reachability from Home Assistant.
- `invalid_auth`: Verify Media Hub `X-Auth-Token` or local `/data/.api_token`.
- `pairing_failed`: Regenerate the pairing PIN on the target TV/device and retry.
- See [`docs/troubleshooting.md`](docs/troubleshooting.md) for full diagnostics instructions.

<!-- readme:auto-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-smarthome-launcher** (or add `https://github.com/FaserF/ha-smarthome-launcher` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`smarthome_launcher`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-smarthome-launcher/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
