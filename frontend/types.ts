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
}

export interface HassLike {
  states: Record<string, { entity_id: string; state: string; attributes: Record<string, unknown> }>;
  callWS: <T = unknown>(msg: Record<string, unknown>) => Promise<T>;
  callService: (domain: string, service: string, data?: Record<string, unknown>) => Promise<unknown>;
  language?: string;
  connected?: boolean;
}
