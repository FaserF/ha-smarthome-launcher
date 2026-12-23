# Troubleshooting

## Connection & Discovery Issues

- **`cannot_connect` during Companion setup**: Confirm the Smart Home Launcher app is running and port `8765` is reachable from Home Assistant (same VLAN or firewall allow rule).
- **`pairing_failed`**: PIN codes expire quickly. Generate a new PIN on the TV/device screen and retry immediately.
- **ADB Wireless Debugging fallback**: On Android 11+, enter both the **Pairing Port** and **6-digit Pairing Code** shown in Developer Options → Wireless Debugging.
- **Media Hub `invalid_auth`**: Supply the Media Hub API key (`X-Auth-Token`) from the add-on configuration or ensure the shared `/data/.api_token` file is readable.

## Transport Fallback Order

The integration prioritizes transports automatically:

1. **Companion `:8765`** (local push WebSocket, lowest latency, zero ADB contention)
2. **Android TV Remote v2** (native protobuf remote control & power state)
3. **ADB TCP / Wireless Debugging** (fallback for legacy devices or opt-in privileged actions)

## Diagnostics & Redacted Logging

Download diagnostics via **Settings → Devices & Services → Smart Home Launcher → ⋮ → Download diagnostics**. All tokens, API keys, pairing PINs, and webhooks are automatically redacted via `ISSUE_KEYS_TO_REDACT` and `faserf_ha_templates.logging_base`.

## Update Store Loops

Updates tagged with `ha_fleet` are intentionally filtered out so Home Assistant does not mirror its own HACS/Supervisor updates back onto launcher devices.
