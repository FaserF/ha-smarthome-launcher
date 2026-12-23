# Installation

## Home Assistant Marketplace (formerly HACS) (Recommended)

[![Open your Home Assistant instance and open the repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-smarthome-launcher&category=integration)

1. Open **Marketplace** (or **HACS**) in Home Assistant.
2. Add `FaserF/ha-smarthome-launcher` as a custom repository (category: **Integration**).
3. Install **Smart Home Launcher** and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration** and select **Smart Home Launcher** (or accept Zeroconf / Supervisor add-on discovery).

## Manual Installation

1. Download `smarthome_launcher.zip` from the [Releases page](https://github.com/FaserF/ha-smarthome-launcher/releases).
2. Extract it into `/config/custom_components/smarthome_launcher/`.
3. Restart Home Assistant.

## Requirements

- Home Assistant `2026.12.0+`
- Automatically installs `faserf-ha-templates` (`v8.6.0`), `androidtvremote2`, `adb-shell`, `adb-shell-wifi`, `aiohttp`, and `spake2-cffi`.
