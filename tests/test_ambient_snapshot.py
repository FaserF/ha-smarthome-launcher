"""Tests for Media-Player mapping, MediaSession updates, and Ambient Snapshot API."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from homeassistant.components.media_player import MediaPlayerState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smarthome_launcher.ambient_api import (
    LOVELACE_SCREENSAVER_KEY,
    AmbientSnapshotView,
    async_build_ambient_snapshot,
)
from custom_components.smarthome_launcher.ambilight_sync import AmbilightSyncCoordinator
from custom_components.smarthome_launcher.const import (
    CONF_AMBIENT_DASHBOARD_PATH,
    CONF_DEVICE_ID,
    CONF_DEVICE_SECRET,
    CONF_HOST,
    CONF_LINKED_MEDIA_PLAYERS,
    CONF_PRIMARY_MEDIA_PLAYER,
    DATA_COORDINATOR_MAP,
    DEFAULT_AMBIENT_DASHBOARD_PATH,
    DOMAIN,
)
from custom_components.smarthome_launcher.coordinator import (
    SmartHomeLauncherCoordinator,
)
from custom_components.smarthome_launcher.media_player import (
    SmartHomeLauncherMediaPlayer,
)
from custom_components.smarthome_launcher.models import LauncherRuntimeData
from custom_components.smarthome_launcher.transport_hub import TransportHub
from custom_components.smarthome_launcher.ws_api import async_register_ws_commands


def _setup_device_entry(
    hass: HomeAssistant,
    *,
    options: dict | None = None,
    device_id: str = "tv-living",
) -> tuple[MockConfigEntry, SmartHomeLauncherCoordinator]:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Living Room TV",
        data={
            CONF_HOST: "192.0.2.60",
            CONF_DEVICE_ID: device_id,
            CONF_DEVICE_SECRET: "d" * 64,
        },
        options=options or {},
    )
    entry.add_to_hass(hass)
    hub = TransportHub()
    coord = SmartHomeLauncherCoordinator(hass, entry, hub)
    entry.runtime_data = LauncherRuntimeData(
        coordinator=coord,
        hub=hub,
        ambilight=AmbilightSyncCoordinator(hass, entry),
    )
    hass.data.setdefault(DATA_COORDINATOR_MAP, {})[entry.entry_id] = coord
    return entry, coord


async def test_options_flow_media_player_mapping(hass: HomeAssistant) -> None:
    """Verify primary_media_player, linked_media_players, and ambient_dashboard_path options."""
    entry, _ = _setup_device_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form"
    schema_keys = {str(k) for k in result["data_schema"].schema}
    assert CONF_PRIMARY_MEDIA_PLAYER in schema_keys
    assert CONF_LINKED_MEDIA_PLAYERS in schema_keys
    assert CONF_AMBIENT_DASHBOARD_PATH in schema_keys

    saved = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_PRIMARY_MEDIA_PLAYER: "media_player.living_tv",
            CONF_LINKED_MEDIA_PLAYERS: ["media_player.jellyfin_tv"],
            CONF_AMBIENT_DASHBOARD_PATH: DEFAULT_AMBIENT_DASHBOARD_PATH,
        },
    )
    assert saved["type"] == "create_entry"
    assert entry.options[CONF_PRIMARY_MEDIA_PLAYER] == "media_player.living_tv"
    assert entry.options[CONF_LINKED_MEDIA_PLAYERS] == ["media_player.jellyfin_tv"]
    assert entry.options[CONF_AMBIENT_DASHBOARD_PATH] == DEFAULT_AMBIENT_DASHBOARD_PATH


async def test_android_media_session_updates_media_player(hass: HomeAssistant) -> None:
    """Verify Android MediaSession payloads populate SmartHomeLauncherMediaPlayer."""
    _, coord = _setup_device_entry(hass)
    player = SmartHomeLauncherMediaPlayer(coord)

    coord.handle_push_event(
        {
            "type": "media",
            "data": {
                "media": {
                    "state": "playing",
                    "title": "Pilot",
                    "artist": "Director",
                    "series": "Example Series",
                    "app_name": "Plezy",
                    "artwork_url": "https://example.invalid/art.jpg",
                    "position": 120,
                    "duration": 2400,
                }
            },
        }
    )
    assert player.state == MediaPlayerState.PLAYING
    assert player.media_title == "Pilot"
    assert player.media_artist == "Director"
    assert player.media_series_title == "Example Series"
    assert player.app_name == "Plezy"
    assert player.media_image_url == "https://example.invalid/art.jpg"
    assert player.media_position == 120
    assert player.media_duration == 2400
    assert player.media_position_updated_at is not None

    coord.apply_ws_status({"media": {"state": "paused", "position": 135}})
    assert player.state == MediaPlayerState.PAUSED
    assert "paused_at" in player.extra_state_attributes


async def test_ambient_snapshot_ws_and_rest_and_paused_grace(
    hass: HomeAssistant, hass_ws_client, hass_client
) -> None:
    """Verify WS and REST ambient_snapshot merge dashboard + options and honor 5m paused grace."""
    _setup_device_entry(
        hass,
        device_id="tv-living",
        options={
            CONF_PRIMARY_MEDIA_PLAYER: "media_player.primary_tv",
            CONF_LINKED_MEDIA_PLAYERS: ["media_player.linked_plex"],
            CONF_AMBIENT_DASHBOARD_PATH: "/dashboard-tv-screensaver/ambient?kiosk",
        },
    )

    store: Store[dict] = Store(hass, 1, LOVELACE_SCREENSAVER_KEY)
    await store.async_save(
        {
            "config": {
                "views": [
                    {
                        "path": "ambient",
                        "cards": [
                            {
                                "type": "custom:smarthome-launcher-ambient-card",
                                "mode": "auto",
                                "weather_entity": "weather.demo",
                                "power_entity": "sensor.demo_power",
                                "media_entities": ["media_player.dash_speaker"],
                                "excluded_lights": ["light.excluded"],
                            }
                        ],
                    }
                ]
            }
        }
    )

    hass.states.async_set(
        "weather.demo", "sunny", {"temperature": 21, "friendly_name": "Demo City"}
    )
    hass.states.async_set("sensor.demo_power", "450", {"unit_of_measurement": "W"})
    hass.states.async_set("light.lamp", "on", {"friendly_name": "Lamp"})
    hass.states.async_set("light.excluded", "on", {"friendly_name": "Excluded"})
    hass.states.async_set(
        "media_player.primary_tv",
        "paused",
        {
            "media_title": "Episode 3",
            "media_series_title": "Test Show",
            "app_name": "Plezy",
            "entity_picture": "/api/media_player_proxy/plezy",
            "media_position": 60,
            "media_duration": 600,
            "paused_at": dt_util.utcnow().isoformat(),
        },
    )

    assert await async_setup_component(hass, "http", {})
    async_register_ws_commands(hass)
    hass.http.register_view(AmbientSnapshotView())
    ws_client = await hass_ws_client(hass)
    await ws_client.send_json(
        {"id": 1, "type": f"{DOMAIN}/ambient_snapshot", "device_id": "tv-living"}
    )
    res = await ws_client.receive_json()
    assert res["success"] is True
    snap = res["result"]
    assert snap["ok"] is True
    assert snap["scenario"] == "media"
    assert snap["is_auto"] is True
    assert snap["weather"]["formatted"] == "21°C"
    assert snap["energy"]["watts"] == 450
    assert snap["energy"]["lights_count"] == 1
    assert snap["media"]["entity_id"] == "media_player.primary_tv"
    assert snap["media"]["source"] == "Plezy"
    assert snap["media"]["state"] == "paused"
    assert snap["media"]["progress_pct"] == 10.0
    assert snap["settings"]["primary_media_player"] == "media_player.primary_tv"
    assert snap["settings"]["linked_media_players"] == ["media_player.linked_plex"]
    assert "media_player.dash_speaker" in snap["settings"]["media_entities"]

    # REST endpoint GET /api/smarthome_launcher/ambient_snapshot?device_id=tv-living
    http_client = await hass_client()
    resp = await http_client.get(f"/api/{DOMAIN}/ambient_snapshot?device_id=tv-living")
    assert resp.status == 200
    rest_json = await resp.json()
    assert rest_json["ok"] is True
    assert rest_json["media"]["title"] == "Episode 3"

    # Paused beyond 5-minute grace period is excluded
    stale_time = (dt_util.utcnow() - timedelta(minutes=6)).isoformat()
    hass.states.async_set(
        "media_player.primary_tv",
        "paused",
        {"media_title": "Stale", "paused_at": stale_time},
    )
    with patch(
        "custom_components.smarthome_launcher.ambient_api.dt_util.now",
        return_value=dt_util.now().replace(hour=14),
    ):
        expired_snap = await async_build_ambient_snapshot(hass, device_id="tv-living")
    assert expired_snap["media"] is None
    assert expired_snap["scenario"] == "ambient"


def test_ambient_news_parse_rss_and_atom() -> None:
    """Verify RSS 2.0 and Atom 1.0 parsing strips Google News source suffixes."""
    from custom_components.smarthome_launcher.ambient_news import parse_rss_xml

    rss = """<?xml version="1.0"?>
    <rss version="2.0"><channel><item>
      <title>Smart Home Launch - TechDaily</title>
      <link>https://example.invalid/story-1</link>
      <source>TechDaily</source>
    </item></channel></rss>"""
    items = parse_rss_xml(rss, "NEWS • TOP", limit=3)
    assert len(items) == 1
    assert items[0]["title"] == "Smart Home Launch"
    assert items[0]["source"] == "TechDaily"
    assert items[0]["qr_url"] == "https://example.invalid/story-1"

    atom = """<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title>Atom Headline</title>
      <link href="https://example.invalid/atom-1"/>
    </entry></feed>"""
    atom_items = parse_rss_xml(atom, "RSS • 1", fallback_source="Blog", limit=3)
    assert len(atom_items) == 1
    assert atom_items[0]["title"] == "Atom Headline"
    assert atom_items[0]["source"] == "Blog"


async def test_ambient_news_disabled_makes_no_requests(hass: HomeAssistant) -> None:
    """Opt-in zero-leak: disabled news returns empty without hitting network."""
    from custom_components.smarthome_launcher.ambient_news import (
        async_fetch_ambient_news,
    )

    with patch(
        "custom_components.smarthome_launcher.ambient_news.async_get_clientsession"
    ) as mock_session:
        result = await async_fetch_ambient_news(hass, enabled=False)
    assert result == []
    mock_session.assert_not_called()


def test_collect_smarthome_alerts_detects_security_and_appliances(
    hass: HomeAssistant,
) -> None:
    """Verify prioritized alert detection for locks, windows, and finished appliances."""
    from custom_components.smarthome_launcher.ambient_news import (
        collect_smarthome_alerts,
    )

    hass.states.async_set(
        "binary_sensor.kitchen_window",
        "on",
        {"friendly_name": "Kitchen Window", "device_class": "window"},
    )
    hass.states.async_set(
        "lock.front_door", "unlocked", {"friendly_name": "Front Door"}
    )
    hass.states.async_set(
        "sensor.washer", "done", {"friendly_name": "Washer"}
    )
    alerts = collect_smarthome_alerts(hass, german=False)
    assert len(alerts) == 3
    assert alerts[0]["severity"] == "critical"
    assert "Front Door" in alerts[0]["title"]
    assert alerts[1]["severity"] == "warning"
    assert "Kitchen Window" in alerts[1]["title"]
    assert alerts[2]["severity"] == "info"
    assert "Washer" in alerts[2]["title"]


async def test_commute_dedup_delay_threshold_and_force_locale(
    hass: HomeAssistant,
) -> None:
    """Commute appears only in bottom KPI pills with (+Y) strictly for delay > 2m."""
    from custom_components.smarthome_launcher.ambient_snapshot_helpers import (
        resolve_commute,
    )

    hass.states.async_set(
        "sensor.leave_now",
        "12",
        {"unit_of_measurement": "min"},
    )
    hass.states.async_set(
        "sensor.departures",
        "08:15",
        {"next_departures": [{"delay": 2}]},
    )
    hass.states.async_set("binary_sensor.delay_flag", "off")
    on_time = resolve_commute(
        hass,
        "sensor.leave_now",
        "binary_sensor.delay_flag",
        None,
        None,
        target_label="City",
        departures_eid="sensor.departures",
        is_de=True,
    )
    assert on_time is not None
    assert on_time["formatted"] == "→ City: 12 min"
    assert on_time["delay_minutes"] == 2

    hass.states.async_set(
        "sensor.departures",
        "08:15",
        {"next_departures": [{"delay": 5}]},
    )
    delayed = resolve_commute(
        hass,
        "sensor.leave_now",
        "binary_sensor.delay_flag",
        None,
        None,
        target_label="City",
        departures_eid="sensor.departures",
        is_de=True,
    )
    assert delayed is not None
    assert delayed["formatted"] == "→ City: 12 min (+5)"
    assert delayed["delayed"] is True

    _setup_device_entry(hass)
    store: Store[dict] = Store(hass, 1, LOVELACE_SCREENSAVER_KEY)
    await store.async_save(
        {
            "config": {
                "views": [
                    {
                        "path": "ambient",
                        "cards": [
                            {
                                "type": "custom:smarthome-launcher-ambient-card",
                                "commute_entity": "sensor.leave_now",
                                "commute_departures_entity": "sensor.departures",
                                "commute_target_label": "City",
                                "force_locale": "de",
                            }
                        ],
                    }
                ]
            }
        }
    )
    snap = await async_build_ambient_snapshot(hass, device_id="tv-living")
    assert snap["settings"]["force_locale"] == "de"
    assert snap["settings"]["wallpaper_motion"] is True
    assert all(i["category"] != "COMMUTE" for i in snap["insights"])
    assert any("→ City: 12 min (+5)" in k for k in snap["kpis"])

