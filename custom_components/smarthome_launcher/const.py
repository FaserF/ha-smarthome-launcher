"""Constants for the Smart Home Launcher integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "smarthome_launcher"
LEGACY_WS_PREFIX: Final = "flick_tv"
NAME: Final = "Smart Home Launcher"
PLATFORMS: Final = [
    "binary_sensor",
    "button",
    "camera",
    "media_player",
    "notify",
    "number",
    "remote",
    "select",
    "sensor",
    "switch",
    "text",
    "update",
]

# Device classes
DEVICE_CLASS_ANDROID_TV: Final = "android_tv"
DEVICE_CLASS_ANDROID_MOBILE: Final = "android_mobile"
DEVICE_CLASS_WINDOWS_DESKTOP: Final = "windows_desktop"
DEVICE_CLASSES: Final = (
    DEVICE_CLASS_ANDROID_TV,
    DEVICE_CLASS_ANDROID_MOBILE,
    DEVICE_CLASS_WINDOWS_DESKTOP,
)

# Transports
TRANSPORT_MQTT: Final = "mqtt"
TRANSPORT_COMPANION: Final = "companion"
TRANSPORT_REMOTE_V2: Final = "androidtv_remote"
TRANSPORT_ADB: Final = "adb"
TRANSPORT_PRIORITY: Final = (
    TRANSPORT_MQTT,
    TRANSPORT_COMPANION,
    TRANSPORT_REMOTE_V2,
)
CONF_MQTT_TOPIC_PREFIX: Final = "mqtt_topic_prefix"
DEFAULT_MQTT_TOPIC_PREFIX: Final = "faserf"

# Setup modes
SETUP_MODE_COMPANION: Final = "companion"
SETUP_MODE_REMOTE_V2: Final = "androidtv_remote"
SETUP_MODE_ADB: Final = "adb"
SETUP_MODE_MEDIA_HUB: Final = "media_hub"
SETUP_MODE_MEDIA_HUB_COMPANION: Final = "media_hub_companion"

# Config Entry keys
CONF_HOST: Final = "host"
CONF_PORT: Final = "port"
CONF_DEVICE_ID: Final = "device_id"
CONF_DEVICE_NAME: Final = "device_name"
CONF_DEVICE_CLASS: Final = "device_class"
CONF_SETUP_MODE: Final = "setup_mode"
CONF_COMPANION_TOKEN: Final = "companion_token"
CONF_DEVICE_SECRET: Final = "device_secret"
CONF_REFRESH_TOKEN_ID: Final = "refresh_token_id"
CONF_USER_ID: Final = "user_id"
CONF_ADB_PORT: Final = "adb_port"
CONF_ADB_PAIR_PORT: Final = "adb_pair_port"
CONF_ADB_PAIR_CODE: Final = "adb_pair_code"
CONF_USE_TLS: Final = "use_tls"
CONF_API_KEY: Final = "api_key"
CONF_WEBHOOK_ID: Final = "webhook_id"
CONF_AUDIO_FORMAT: Final = "audio_format"
CONF_POLLING_INTERVAL: Final = "polling_interval"

# Option keys
CONF_ALLOW_PRIVILEGED_ACTIONS: Final = "allow_privileged_actions"
CONF_PARENT_PIN: Final = "parent_pin"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_PANEL_ENABLED: Final = "panel_enabled"
CONF_PANEL_TITLE: Final = "panel_title"
CONF_PANEL_ICON: Final = "panel_icon"
CONF_AMBILIGHT_ENABLED: Final = "ambilight_enabled"
CONF_AMBILIGHT_MODE: Final = "ambilight_mode"
CONF_AMBILIGHT_LIGHTS: Final = "ambilight_lights"
CONF_AMBILIGHT_SEGMENTS: Final = "ambilight_segments"
CONF_AMBILIGHT_FALLBACK_LIGHT: Final = "ambilight_fallback_light"
CONF_AMBILIGHT_MIN_INTERVAL: Final = "ambilight_min_interval"
CONF_AMBILIGHT_GUARD_ENTITIES: Final = "ambilight_guard_entities"
CONF_BRIEFING_WEATHER_ENTITY: Final = "briefing_weather_entity"
CONF_BRIEFING_PRECIP_ENTITY: Final = "briefing_precip_entity"
CONF_BRIEFING_WARNING_ENTITY: Final = "briefing_warning_entity"
CONF_BRIEFING_ENERGY_ENTITY: Final = "briefing_energy_entity"
CONF_BRIEFING_CALENDARS: Final = "briefing_calendars"
CONF_BRIEFING_MEDIA_ENTITIES: Final = "briefing_media_entities"
CONF_BRIEFING_TRANSIT_ENTITIES: Final = "briefing_transit_entities"
CONF_BRIEFING_EXCLUDED_LIGHTS: Final = "briefing_excluded_lights"
CONF_SYNC_ENTITY_ALLOWLIST: Final = "sync_entity_allowlist"
CONF_SYNC_EXCLUDED_ENTITIES: Final = "sync_excluded_entities"
DEFAULT_SYNC_EXCLUDED_PATTERNS: Final[tuple[str, ...]] = (
    "switch.*_route_*",
    "switch.*_internetzugang",
    "switch.*_internetzugriff",
    "switch.mcp_*",
    "switch.adaptive_lighting_*",
    "switch.*_port_forward_*",
    "*_physical_radio*",
)
CONF_SCREENSAVER_SCENARIO: Final = "screensaver_scenario"
CONF_PRIMARY_MEDIA_PLAYER: Final = "primary_media_player"
CONF_LINKED_MEDIA_PLAYERS: Final = "linked_media_players"
CONF_AMBIENT_DASHBOARD_PATH: Final = "ambient_dashboard_path"
CONF_WALLPAPER_TYPE: Final = "wallpaper_type"
CONF_WALLPAPER_MODE: Final = "wallpaper_mode"
CONF_WALLPAPER_CATEGORY: Final = "wallpaper_category"
CONF_WALLPAPER_INTERVAL_SECONDS: Final = "wallpaper_interval_seconds"
CONF_LIVE_WALLPAPER_TIMEOUT_MINUTES: Final = "live_wallpaper_timeout_minutes"
CONF_IDLE_DIM_LEVEL: Final = "idle_dim_level"
CONF_PIXABAY_API_KEY: Final = "pixabay_api_key"
CONF_PEXELS_API_KEY: Final = "pexels_api_key"
CONF_CUSTOM_WALLPAPER_URLS: Final = "custom_wallpaper_urls"
WALLPAPER_TYPES: Final = ("static", "live")
WALLPAPER_MODES: Final = ("random", "category", "live_weather")
WALLPAPER_CATEGORIES: Final = (
    "nature",
    "mountains",
    "ocean",
    "forest",
    "space",
    "city",
    "night",
    "cozy",
    "abstract",
)
DEFAULT_WALLPAPER_TYPE: Final = "static"
DEFAULT_WALLPAPER_MODE: Final = "live_weather"
DEFAULT_WALLPAPER_CATEGORY: Final = "nature"
DEFAULT_WALLPAPER_INTERVAL_SECONDS: Final = 60
DEFAULT_LIVE_WALLPAPER_TIMEOUT_MINUTES: Final = 15
DEFAULT_IDLE_DIM_LEVEL: Final = 0.58
CONF_FORCE_LOCALE: Final = "force_locale"
DEFAULT_FORCE_LOCALE: Final = "auto"
VALID_FORCE_LOCALES: Final = ("auto", "de", "en")
CONF_WALLPAPER_MOTION: Final = "wallpaper_motion"
DEFAULT_WALLPAPER_MOTION: Final = True
CONF_COMMUTE_TARGET_LABEL: Final = "commute_target_label"
CONF_COMMUTE_DELAY_MINUTES_ENTITY: Final = "commute_delay_minutes_entity"
CONF_COMMUTE_DEPARTURES_ENTITY: Final = "commute_departures_entity"
CONF_MCP_ENABLED: Final = "mcp_enabled"
CONF_MCP_API_TOKEN: Final = "mcp_api_token"
CONF_MCP_READ_ONLY: Final = "mcp_read_only"

# Defaults
DEFAULT_COMPANION_PORT: Final = 8765
DEFAULT_MEDIA_HUB_PORT: Final = 8198
DEFAULT_AUDIO_FORMAT: Final = "flac"
AUDIO_FORMATS: Final = ("flac", "mp3", "pcm")
AUTOMIX_MODES: Final = (
    "off",
    "classic_crossfade",
    "smart_dj_bass_swap",
    "album_gapless_aware",
)
DSP_PRESETS: Final = (
    "flat",
    "bass_boost",
    "vocal_clarity",
    "studio_reference",
    "electronic",
    "late_night",
)
MEDIA_HUB_LOCAL_HOSTS: Final = (
    "local-media-hub",
    "media-hub",
    "localhost",
    "127.0.0.1",
)
DEFAULT_REMOTE_V2_PORT: Final = 6466
DEFAULT_ADB_PORT: Final = 5555
DEFAULT_SCAN_INTERVAL: Final = 30
DEFAULT_REQUEST_TIMEOUT: Final = 10
DEFAULT_SCREENSHOT_MIN_INTERVAL: Final = 2.0
DEFAULT_AMBILIGHT_MIN_INTERVAL: Final = 10.0
DEFAULT_ALLOW_PRIVILEGED_ACTIONS: Final = False
DEFAULT_PANEL_ENABLED: Final = True
DEFAULT_PANEL_TITLE: Final = "Smart Home Launcher"
DEFAULT_PANEL_ICON: Final = "mdi:television-box"
DEFAULT_AMBILIGHT_MODE: Final = "off"
DEFAULT_SCREENSAVER_SCENARIO: Final = "auto"
DEFAULT_AMBIENT_DASHBOARD_PATH: Final = "/dashboard-tv-screensaver/ambient?kiosk"

AMBILIGHT_MODES: Final = ("off", "wallpaper", "screen", "music")
SCREENSAVER_SCENARIOS: Final = (
    "auto",
    "ambient",
    "media",
    "morning",
    "night-clock",
    "energy",
    "news",
)

# Events
EVENT_WALLPAPER_SYNC: Final = f"{DOMAIN}_wallpaper_sync"
EVENT_NOTIFICATION_ACTION: Final = f"{DOMAIN}_notification_action"
LEGACY_EVENT_NOTIFICATION_ACTION: Final = "flick_tv_notification_action"

# Storage & HA data keys
STORAGE_VERSION: Final = 1
STORAGE_KEY_SETTINGS: Final = f"{DOMAIN}.synced_settings"
STORAGE_KEY_AMBIENT: Final = f"{DOMAIN}.ambient_settings"
STORAGE_KEY_BACKUPS: Final = f"{DOMAIN}.backups"
STORAGE_KEY_ADB_KEYS: Final = f"{DOMAIN}_adb_keys"
STORAGE_KEY_REMOTE_CERTS: Final = f"{DOMAIN}_remote_certs"

DATA_COORDINATOR_MAP: Final = f"{DOMAIN}_coordinators"
DATA_MEDIA_HUB_MAP: Final = f"{DOMAIN}_media_hub_coordinators"
DATA_WS_REGISTERED: Final = f"{DOMAIN}_ws_registered"
DATA_PANEL_REGISTERED: Final = f"{DOMAIN}_panel_registered"
DATA_STATIC_REGISTERED: Final = f"{DOMAIN}_static_registered"
DATA_DASHBOARD_REGISTERED: Final = f"{DOMAIN}_dashboard_registered"
DATA_SERVICES_REGISTERED: Final = f"{DOMAIN}_services_registered"
DATA_AMBIENT_VIEW_REGISTERED: Final = f"{DOMAIN}_ambient_view_registered"
DATA_ACTIVE_WS_SESSIONS: Final = f"{DOMAIN}_ws_sessions"
DATA_PENDING_NOTIFICATIONS: Final = f"{DOMAIN}_pending_notifications"

PANEL_URL_PATH: Final = "smarthome-launcher"
STATIC_URL_PATH: Final = f"/{DOMAIN}_static"
DASHBOARD_URL_PATH: Final = f"/{DOMAIN}_static/dashboard/smarthome-launcher-cards.js"

# Protocol limits
WS_PROTOCOL_VERSION: Final = 2
LEGACY_WS_PROTOCOL_VERSION: Final = 1
MAX_WS_FRAME_BYTES: Final = 512 * 1024
MAX_WALLPAPERS: Final = 500
MAX_HOME_TEXT_LEN: Final = 120
MAX_NOTIFICATION_TITLE_LEN: Final = 100
MAX_NOTIFICATION_MSG_LEN: Final = 2048
MAX_NOTIFICATION_ACTIONS: Final = 2
MAX_ACTION_LABEL_LEN: Final = 32
MAX_NOTIFICATION_TIMEOUT: Final = 120
EXCLUDED_UPDATE_SOURCES: Final = frozenset({"ha_fleet", "home_assistant", "ha"})

# Services
SERVICE_ADB_COMMAND: Final = "adb_command"
SERVICE_DOWNLOAD: Final = "download"
SERVICE_UPLOAD: Final = "upload"
SERVICE_LEARN_SENDEVENT: Final = "learn_sendevent"
SERVICE_LAUNCH_APP: Final = "launch_app"
SERVICE_STOP_PROCESS: Final = "stop_process"
SERVICE_INSTALL_APK: Final = "install_apk"
SERVICE_UNINSTALL_APP: Final = "uninstall_app"
SERVICE_SET_TWEAK: Final = "set_tweak"
SERVICE_DEBLOAT_PACKAGE: Final = "debloat_package"
SERVICE_OPEN_CAMERA: Final = "open_camera"
SERVICE_SEND_NOTIFICATION: Final = "send_notification"
SERVICE_SEND_TEXT: Final = "send_text"
SERVICE_SEND_POINTER: Final = "send_pointer"
SERVICE_PUSH_WALLPAPERS: Final = "push_wallpapers"
SERVICE_SYNC_SETTINGS: Final = "sync_settings"
SERVICE_BACKUP_CONFIG: Final = "backup_config"
SERVICE_RESTORE_CONFIG: Final = "restore_config"
SERVICE_GET_BRIEFING_CONTEXT: Final = "get_briefing_context"
SERVICE_PLAY_URI: Final = "play_uri"
SERVICE_INSTALL_EXTENSION: Final = "install_extension"
SERVICE_CREATE_TOGETHER_SESSION: Final = "create_together_session"
SERVICE_JOIN_TOGETHER_SESSION: Final = "join_together_session"
SERVICE_TRANSFER_PLAYLIST: Final = "transfer_playlist"
SERVICE_PLAY_DEEP_LINK: Final = "play_deep_link"
SERVICE_HANDOFF: Final = "handoff"
SERVICE_HANDOFF_PROXIMITY: Final = "handoff_proximity"

# Redaction keys for diagnostics & repair issues (HA 2026.12+)
ISSUE_KEYS_TO_REDACT: Final = frozenset(
    {
        "adb_key",
        "adb_pair_code",
        "api_key",
        "companion_token",
        "cookie",
        "device_secret",
        "host",
        "ip",
        "mac",
        "parent_pin",
        "password",
        "pin",
        "refresh_token",
        "refresh_token_id",
        "secret",
        "sp_dc",
        "token",
        "username",
        "webhook_id",
    }
)
