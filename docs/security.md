# Security

## Privileged Action Gate

Destructive or elevated device actions (`adb_command`, screenshot `camera`, APK sideload, app uninstall, and package debloat) are **disabled by default** (`allow_privileged_actions: false`). Enable them explicitly per device in the Options flow.

## Zero-Copy Token Lifecycle

- Companion pairing mints a dedicated scoped Home Assistant `RefreshToken` per device entry.
- Device WebSocket commands validate `device_secret` using constant-time HMAC comparison (`hmac.compare_digest`).
- Deleting a config entry automatically revokes its `RefreshToken`.

## Diagnostics & Logging Redaction

- Unified logging is initialized through `faserf_ha_templates.logging_base` with secret scrubbing and a bounded ring buffer.
- Diagnostics apply `ISSUE_KEYS_TO_REDACT`, scrubbing `api_key`, `companion_token`, `device_secret`, `refresh_token_id`, `parent_pin`, `webhook_id`, `mcp_api_token`, and network identifiers.

## Reporting Vulnerabilities

See [`SECURITY.md`](../SECURITY.md) for private vulnerability disclosure instructions.
