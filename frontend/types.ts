export interface LauncherUpdateItem {
  id: string;
  name: string;
  source: string;
  installed_version?: string | null;
  latest_version?: string | null;
  update_available: boolean;
  in_progress: boolean;
  progress?: number | null;
}

export interface LauncherDevice {
  entry_id: string;
  device_id: string;
  device_name: string;
  device_class: string;
  online: boolean;
  active_transport?: string | null;
  launcher_version?: string | null;
  foreground_app?: string | null;
  active_profile_id?: string | null;
  profiles: Array<{ id: string; name: string; child: boolean }>;
  themes: string[];
  active_theme?: string | null;
  home_banner_text: string;
  vitals: {
    cpu_percent?: number | null;
    ram_percent?: number | null;
    storage_free_percent?: number | null;
    net_rx_kbps?: number | null;
    net_tx_kbps?: number | null;
    local_adb_ready: boolean;
    accessibility_ready: boolean;
  };
  updates: LauncherUpdateItem[];
}

export interface AmbientSettings {
  interval_seconds: number;
  wallpaper_source: string;
  custom_url: string;
  show_weather: boolean;
  show_energy: boolean;
  show_calendar: boolean;
  show_media: boolean;
  show_updates: boolean;
  show_seconds: boolean;
  energy_saver: boolean;
  dim_level: number;
  wallpaper_type?: "static" | "live";
  wallpaper_mode?: "random" | "category" | "live_weather";
  wallpaper_category?: string;
  live_wallpaper_timeout_minutes?: number;
  time_format?: "24h" | "12h";
  spatial_depth_mode?: "off" | "subtle" | "cinema";
  force_locale?: "auto" | "de" | "en";
  wallpaper_motion?: boolean;
}

export interface AmbientWallpaper {
  url: string;
  title: string;
  source: string;
  media_type?: "image" | "video";
  poster_url?: string;
  reason?: string;
  theme?: string;
}

export interface AmbientInsightCard {
  id?: string;
  kind?: string;
  triage_tier?: string;
  category: string;
  icon?: string;
  title: string;
  subtitle: string;
  accent_hex?: string;
  qr_url?: string;
  qr_caption?: string;
  image_url?: string;
  camera_entity_id?: string;
  dwell_multiplier?: number;
  live_card?: { progress?: number | null; eta_text?: string; status_text?: string } | null;
}

export interface AmbientSpotlightStage {
  primary_card: AmbientInsightCard | null;
  secondary_card: AmbientInsightCard | null;
  items: AmbientInsightCard[];
  status_pills: string[];
  has_pinned_alert: boolean;
}

export interface AmbientHourlyForecast {
  time: string;
  icon: string;
  temp: string;
}

export interface AmbientScreensaverPayload {
  ok: boolean;
  fallback?: boolean;
  settings?: Partial<AmbientSettings> & {
    dim_percent?: number;
    ken_burns?: boolean;
    oled_shift?: boolean;
    show_smarthome?: boolean;
    show_agents?: boolean;
    subreddits?: string;
    spatial_depth_mode?: "off" | "subtle" | "cinema";
  };
  wallpapers?: AmbientWallpaper[];
  insights?: AmbientInsightCard[];
  kpis?: string[];
  weather_formatted?: string;
  weather_subtitle?: string;
  hourly_forecast?: AmbientHourlyForecast[];
  commute_status?: string;
}

export interface AmbientServerMedia {
  entity_id: string;
  title: string;
  artist: string;
  subtitle: string;
  source: string;
  state: string;
  picture?: string | null;
  backdrop?: string | null;
  progress_pct: number;
  position_sec: number;
  duration_sec: number;
}

export interface AmbientServerSnapshot {
  ok: boolean;
  scenario: string;
  is_auto: boolean;
  weather?: {
    formatted: string;
    subtitle: string;
    condition?: string | null;
    location: string;
    hourly_forecast: AmbientHourlyForecast[];
    warning?: string | null;
  };
  commute?: {
    value: string;
    unit: string;
    formatted: string;
    delayed: boolean;
    cancelled: boolean;
    delay_minutes?: number;
  } | null;
  energy?: {
    value: string | null;
    unit: string;
    watts: number | null;
    lights_count: number;
    active_lights: string[];
  };
  media: AmbientServerMedia | null;
  active_notices?: Array<Record<string, unknown>>;
  appliances?: Array<Record<string, unknown>>;
  spotlight_stage?: AmbientSpotlightStage;
  insights: AmbientInsightCard[];
  kpis: string[];
  wallpapers: AmbientWallpaper[];
  settings?: Partial<AmbientSettings> & {
    primary_media_player?: string | null;
    linked_media_players?: string[];
    media_entities?: string[];
    ambient_dashboard_path?: string;
  };
}

export interface HassLike {
  states: Record<
    string,
    {
      entity_id: string;
      state: string;
      attributes: Record<string, unknown>;
      last_changed?: string;
      last_updated?: string;
    }
  >;
  entities?: Record<string, { hidden?: boolean; hidden_by?: string | null; area_id?: string | null }>;
  callWS: <T = unknown>(msg: Record<string, unknown>) => Promise<T>;
  callService: (domain: string, service: string, data?: Record<string, unknown>) => Promise<unknown>;
  language?: string;
  connected?: boolean;
}
