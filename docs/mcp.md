# Smart Home Launcher MCP Server (`/api/smarthome_launcher/mcp`)

`ha-smarthome-launcher` exposes an **opt-in** stateless Streamable HTTP MCP server (`faserf-ha-templates`, JSON-RPC 2.0) for device discovery and control across TV, mobile, and desktop clients.

## Configuration (Opt-In)

Open **Settings → Devices & Services → Smart Home Launcher → Configure**:

| Option | Default | Description |
| :--- | :--- | :--- |
| `mcp_enabled` | `false` | Enables `/api/smarthome_launcher/mcp` (HTTP `404` when disabled). |
| `mcp_api_token` | `""` | Dedicated Bearer / `?token=` secret (auto-generated when enabled if blank). |
| `mcp_read_only` | `false` | Hides and blocks all mutating tools. |

## Tools

- `launcher_list_devices`, `launcher_trigger_briefing` (read-only)
- `launcher_launch_app`, `launcher_stop_app`, `launcher_send_remote_key`, `launcher_media_control`
- `launcher_send_notification`, `launcher_open_camera`, `launcher_ambilight_control`, `launcher_set_tweak`
- `launcher_adb_command` (also gated by `allow_privileged_actions` per device)
