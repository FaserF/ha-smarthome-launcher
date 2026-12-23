# AI Agent Reference: ha-smarthome-launcher

- Public repository: zero private hostnames, Tailscale IPs, personal Telegram IDs, or hardcoded personal HA entity IDs.
- All source files <= 500 lines. Async I/O (`aiohttp`). No `raise e` or `except: pass`.
- HA 2026.12+ Platinum quality scale: `entry.runtime_data`, `UpdateFailedUnreachable`, `ISSUE_KEYS_TO_REDACT`, `has_entity_name = True`, `en`/`de` translations.
- Privileged device actions (`adb_command`, screenshot `camera`, `install_apk`, `uninstall_app`, `debloat_package`) must remain gated behind `allow_privileged_actions`.
