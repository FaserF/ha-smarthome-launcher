# Configuration

Smart Home Launcher supports five setup modes from a single config flow menu:

| Mode | Use Case |
| :--- | :--- |
| **Companion (`:8765`)** | Primary mode for Smart Home Launcher on Android TV, Mobile/Tablet & Windows Desktop. Zero-copy `RefreshToken` provisioning + push WebSocket sync. |
| **Android TV Remote v2** | Stock Android TV / Google TV PIN pairing without installing the Companion app. |
| **ADB / Wireless Debugging** | Legacy TCP `:5555` or Android 11+ Wireless Debugging pairing code fallback. |
| **Media Hub Add-on / Server** | Connects to Revera Media Hub (`:8198`), replacing `FaserF/ha-revera`. |
| **Media Hub Companion (Webhook)** | Push-based playback & command relay for the Revera JS companion extension. |

## Options Flow

Open **Configure** on any device entry to adjust:

- **Privileged Actions (`allow_privileged_actions`)**: Default `false`. Enables `adb_command`, screenshot `camera`, APK sideload, uninstall, and debloat.
- **Parental PIN (`parent_pin`)**: Optional PIN gate protecting child-profile switches and privileged actions.
- **Sidebar Panel (`panel_enabled`)**: Show or hide the Lit 3 control panel.
- **Polling Interval (`scan_interval`)**: Fallback refresh interval (`10–300s`).
- **Audio Format (`audio_format`)**: Default stream format (`flac`, `mp3`, `pcm`) for Media Hub.
- **Ambilight Sync**: Enable mode, target `light.*` entities, segment lights, fallback light, minimum interval (`2–120s`), and darkness/media guard entities.
- **Briefing Entities**: Optional weather, precipitation, warning, energy, calendar, media player, and transit entities exposed via `get_briefing_context`.
- **MCP Server**: Opt-in `/api/smarthome_launcher/mcp` endpoint (`mcp_enabled`, `mcp_api_token`, `mcp_read_only`). See [`docs/mcp.md`](mcp.md).

## Removal

Deleting a config entry automatically revokes its provisioned Home Assistant `RefreshToken`, unregisters any Media Hub webhook, and restores Ambilight light states.
