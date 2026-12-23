# Media Hub & Revera Companion

`FaserF/ha-smarthome-launcher` fully absorbs `FaserF/ha-revera` with 100% feature parity, supporting both direct **Media Hub Add-on / Server** polling + WebSocket streaming and **Companion Webhook** mode.

## Entities Created

| Platform | Entity Key | Description |
| :--- | :--- | :--- |
| `media_player` | `player` | Full playback, seek, volume, shuffle, repeat, Cast, and stream control |
| `sensor` | `connection_state` | `connected` / `disconnected` hub status |
| `sensor` | `loaded_extensions` | Count of active Media Hub extensions |
| `sensor` | `spotify_cdp_capability` | Spotify CDP bridge health (`ready`, `unavailable`, etc.) |
| `binary_sensor` | `ad_mute_active` | Active when automatic ad-muting is engaged |
| `switch` | `sink_mute` | PulseAudio output sink mute toggle |
| `select` | `automix_mode` | Smart DJ / Automix transition mode |
| `select` | `dsp_preset` | Equalizer / DSP audio profile |
| `number` | `crossfade_duration` | Track crossfade duration in seconds |

## Services

- `smarthome_launcher.play_uri` — Play a Spotify, YouTube Music, SoundCloud, or local URI
- `smarthome_launcher.play_deep_link` — Open a `mediahub://` deep link
- `smarthome_launcher.install_extension` — Install an extension by ID or URL
- `smarthome_launcher.create_together_session` — Start a Listen Together room
- `smarthome_launcher.join_together_session` — Join an existing Listen Together room
- `smarthome_launcher.transfer_playlist` — Export/transfer tracks as an M3U playlist

## Companion Extensions

The companion extension catalog is published in `revera_extensions/index.json` and packaged by `scripts/package_extensions.py`:

- `io.github.faserf.ha_revera_companion`
- `io.github.faserf.group_sessions_sync`
- `io.github.faserf.ytmusic_cli_bridge`
- `io.github.faserf.soundcloud_cli_bridge`

## Media Source

Browse playlists, liked tracks, and live audio streams directly in Home Assistant's **Media** browser under **Smart Home Launcher**.
