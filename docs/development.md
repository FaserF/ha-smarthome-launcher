# Development

## Local Python Test Environment

```bash
python3.14 -m venv /tmp/ha-test-venv
/tmp/ha-test-venv/bin/pip install -e . pytest pytest-homeassistant-custom-component ruff mypy
/tmp/ha-test-venv/bin/pytest tests/ -v
/tmp/ha-test-venv/bin/ruff check custom_components tests scripts
```

## Frontend Build (Lit 3 Panel & Cards)

```bash
cd frontend
npm ci
npm test
npm run build
```

Built bundles are written to:

- `custom_components/smarthome_launcher/static/dashboard/smarthome-launcher-cards.js`
- `custom_components/smarthome_launcher/static/panel/smarthome-launcher-panel.js`

## Packaging Releases & Companion Extensions

```bash
python3 scripts/package_extensions.py
```

Outputs `dist/smarthome_launcher.zip`, companion extension `.zip` archives, and `dist/index.json` with SHA-256 checksums.

## Fleet Standards

All files must stay `≤ 500` lines (excluding generated Vite bundles declared in `.github/hermes-repo.yml`). Common helpers are imported from centralized `faserf-ha-templates` (`v8.6.0`).
