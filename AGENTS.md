# AI Agent Reference: ha-smarthome-launcher

- Public repository: zero private hostnames, Tailscale IPs, personal Telegram IDs, or hardcoded personal HA entity IDs.
- All source files <= 500 lines. Async I/O (`aiohttp`). No `raise e` or `except: pass`.
- HA 2026.12+ Platinum quality scale: `entry.runtime_data`, `UpdateFailedUnreachable`, `ISSUE_KEYS_TO_REDACT`, `has_entity_name = True`, `en`/`de` translations.
- Privileged device actions (`adb_command`, screenshot `camera`, `install_apk`, `uninstall_app`, `debloat_package`) must remain gated behind `allow_privileged_actions`.

---

<!-- faserf-agents-tooling-v10 -->

## Tooling, MCPHub & Template-First Centralization (`v10`)

- **Local `gh` CLI First:** Always use local `gh` CLI subcommands (`gh pr`, `gh issue`, `gh run`, `gh workflow`, `gh release`, `gh repo`) with `--json` / `--jq` for GitHub operations (`gh api` only when no subcommand exists).
- **MCPHub-First Strategy (Infisical + SSH Fallback):** Prefer MCPHub (`$MCPHUB_URL`, `Authorization: Bearer $MCPHUB_TOKEN`, optional `MCPHUB_USE_INFISICAL=true`) for external services and remote host execution via `scripts/mcphub_remote.py` (smart compaction with `.raw` recovery) whenever it saves tokens or centralizes auth. Keep native SSH (`ssh <alias>`) as fallback if MCPHub is unreachable. Never spawn duplicate local MCP servers or hardcode credentials.
- **Template-First (`FaserF/repo-template` SSoT):** Centralize reusable CI workflows (`reusable-*.yml@v10`), design tokens (`@faserf/tokens@10`), UI kits (`@faserf/*`), SDKs (`faserf-*`), and resilient HTTP clients in [`FaserF/repo-template`](https://github.com/FaserF/repo-template). If a shared capability is missing there, implement it in `FaserF/repo-template` first — **push directly to `main` when acting as repository owner (`FaserF`), or open a focused Pull Request for everyone else** — and run guided `/grill-me` playbooks via `prompts/` (`python3 scripts/run_prompt.py`).
