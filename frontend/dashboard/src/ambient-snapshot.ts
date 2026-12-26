import type {
  AmbientInsightCard,
  AmbientScreensaverPayload,
  AmbientWallpaper,
  HassLike,
} from "../../types";
import {
  type MediaInfo,
  type SortedCalendarInsight,
  type TvScenario,
  getActiveLights,
  getActiveMedia,
  getSortedCalendarEvents,
  resolveActiveScenario,
} from "./ambient-scenarios";

export interface AmbientCardConfig {
  title?: string;
  locale?: string;
  location_label?: string;
  commute_label?: string;
  commute_target_label?: string;
  force_locale?: "auto" | "de" | "en";
  wallpaper_motion?: boolean;
  mode?: string;
  weather_entity?: string;
  rain_entity?: string;
  precipitation_entity?: string;
  warning_entity?: string;
  commute_entity?: string;
  commute_delay_entity?: string;
  commute_delay_minutes_entity?: string;
  commute_departures_entity?: string;
  commute_cancel_entity?: string;
  power_entity?: string;
  energy_entity?: string;
  transit_entities?: string[];
  media_entities?: string[];
  calendar_entities?: string[];
  excluded_lights?: string[];
  mode_helper_entity?: string;
  wallpapers?: Array<string | AmbientWallpaper>;
  wallpaper_interval_sec?: number;
  show_seconds?: boolean;
  time_format?: "24h" | "12h";
  dim_level?: number;
  refresh_sec?: number;
  enable_news?: boolean;
  news_topics?: string[];
  news_query?: string;
  news_rss_urls?: string[];
  show_alerts?: boolean;
  spatial_depth_mode?: "off" | "subtle" | "cinema";
}

export interface AmbientAlertItem {
  severity: string;
  title: string;
  detail: string;
}

export interface AmbientSnapshot {
  weather?: {
    temp?: string | number;
    state: string;
    condition?: string;
    icon: string;
    label: string;
    locationLabel: string;
  };
  rain?: { value: string; unit: string };
  warning?: string;
  hasWarning: boolean;
  commute?: { value: string; unit: string; formatted: string; delayed: boolean; cancelled: boolean; delayMinutes: number };
  energy?: { value: string; unit: string; watts: number | null };
  media: MediaInfo | null;
  calendar?: { title: string; startTime?: string };
  calendarEvents: SortedCalendarInsight[];
  activeLights: string[];
  lightsCount: number;
  alerts?: AmbientAlertItem[];
  scenario: TvScenario;
  isAuto: boolean;
  updatedAt: number;
}

export const OFFLINE_EVENT_NAME = "faserf-ha-offline-change";
export const OFFLINE_PILL_TEXT = "HA restarting / unreachable (last state)";

export function getOfflinePillText(isDe: boolean): string {
  return isDe
    ? "HA startet neu / nicht erreichbar (letzter Stand)"
    : OFFLINE_PILL_TEXT;
}

export const FALLBACK_WALLPAPERS: AmbientWallpaper[] = [
  { url: "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85", title: "Yosemite Valley Mist", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85", title: "Alpine Peaks", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1511497584788-87676104235f?auto=format&fit=crop&w=1920&q=85", title: "Forest Morning Fog", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1920&q=85", title: "Highland Valley Glow", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1920&q=85", title: "Tropical Sunset Horizon", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85", title: "Orbital Earth Night", source: "NASA / Curated", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1920&q=85", title: "Starry Snow Peaks", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=1920&q=85", title: "Metropolitan Twilight", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1920&q=85", title: "Mountain Lake Reflection", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=1920&q=85", title: "Sunlit Deep Forest", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?auto=format&fit=crop&w=1920&q=85", title: "Rain Drops on Glass", source: "Curated 4K", media_type: "image" },
  { url: "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1920&q=85", title: "Dramatic Storm Clouds", source: "Curated 4K", media_type: "image" },
];

export const COND_MAP: Record<string, [string, string, string]> = {
  sunny: ["☀️", "Sonnig", "Sunny"],
  "clear-night": ["🌙", "Sternenklar", "Clear night"],
  clear: ["☀️", "Klar", "Clear"],
  partlycloudy: ["⛅", "Teilw. bewölkt", "Partly cloudy"],
  cloudy: ["☁️", "Bewölkt", "Cloudy"],
  fog: ["🌫️", "Nebel", "Fog"],
  rainy: ["🌧️", "Regen", "Rain"],
  pouring: ["🌧️", "Starkregen", "Heavy rain"],
  snowy: ["🌨️", "Schnee", "Snow"],
  "snowy-rainy": ["🌨️", "Schneeregen", "Sleet"],
  hail: ["🌨️", "Hagel", "Hail"],
  lightning: ["⛈️", "Gewitter", "Thunderstorm"],
  "lightning-rainy": ["⛈️", "Gewitter", "Thunderstorm"],
  windy: ["💨", "Windig", "Windy"],
  "windy-variant": ["💨", "Windig", "Windy"],
};

export function isGermanLocale(locale?: string): boolean {
  const norm = (locale ?? "").trim().toLowerCase();
  if (!norm) return true;
  return norm.startsWith("de");
}

export function formatWeatherCondition(
  state: string | undefined,
  isDe: boolean
): [string, string] {
  const entry = state ? COND_MAP[state] : undefined;
  if (entry) return [entry[0], isDe ? entry[1] : entry[2]];
  return ["🌤️", state ?? ""];
}

export function readStateValue(hass: HassLike | undefined, entityId?: string): string | undefined {
  if (!entityId || !hass?.states) return undefined;
  const st = hass.states[entityId];
  return st && st.state !== "unknown" && st.state !== "unavailable" ? st.state : undefined;
}

function isFlagOn(hass: HassLike | undefined, entityId?: string): boolean {
  const val = readStateValue(hass, entityId)?.toLowerCase();
  return val === "on" || val === "true" || val === "yes";
}

export function isHaOffline(hass?: HassLike, win?: { __faserfHaOffline?: boolean }): boolean {
  if (hass?.connected === false) return true;
  if (win?.__faserfHaOffline === true) return true;
  return false;
}

export function isKioskLocation(search = ""): boolean {
  if (!search) return false;
  try {
    return new URLSearchParams(search).has("kiosk");
  } catch {
    return search.includes("kiosk");
  }
}

export function resolveEffectiveMode(
  cfg: AmbientCardConfig,
  hass?: HassLike,
  manualOverride?: string
): string | undefined {
  if (manualOverride && manualOverride !== "auto") return manualOverride;
  const helperMode = readStateValue(hass, cfg.mode_helper_entity);
  if (helperMode && helperMode !== "auto") return helperMode;
  if (cfg.mode && cfg.mode !== "auto") return cfg.mode;
  return undefined;
}

function resolveWarningText(
  hass: HassLike | undefined,
  entityId: string | undefined,
  isDe: boolean
): { warning?: string; hasWarning: boolean } {
  if (!entityId || !hass?.states) return { hasWarning: false };
  const st = hass.states[entityId];
  if (!st || st.state === "unknown" || st.state === "unavailable") return { hasWarning: false };

  const warnName =
    typeof st.attributes?.warning_1_name === "string" ? st.attributes.warning_1_name.trim() : "";
  if (warnName) {
    return { warning: warnName, hasWarning: true };
  }
  const headline =
    typeof st.attributes?.warning_1_headline === "string"
      ? st.attributes.warning_1_headline.trim()
      : "";
  if (headline) {
    return { warning: headline, hasWarning: true };
  }

  const raw = st.state.trim();
  const norm = raw.toLowerCase();
  if (!raw || norm === "0" || norm === "none" || norm === "off" || norm === "level 0") {
    return { hasWarning: false };
  }
  if (/^\d+$/.test(raw)) {
    const level = Number(raw);
    if (level <= 0) return { hasWarning: false };
    return {
      warning: isDe ? `Wetterwarnung (Stufe ${level})` : `Weather warning (Level ${level})`,
      hasWarning: true,
    };
  }
  return { warning: raw, hasWarning: true };
}

export function normalizeWallpapers(
  list: Array<string | AmbientWallpaper> | undefined
): AmbientWallpaper[] {
  if (!list?.length) return [];
  return list
    .map((item) =>
      typeof item === "string" ? { url: item, title: "", source: "" } : item
    )
    .filter((item) => Boolean(item.url));
}

export function mergeWallpaperPool(
  configured: Array<string | AmbientWallpaper> | undefined,
  customUrl: string | undefined,
  snapshotWallpapers: AmbientWallpaper[] | undefined,
  payloadWallpapers: AmbientWallpaper[] | undefined
): AmbientWallpaper[] {
  const seen = new Set<string>();
  const merged: AmbientWallpaper[] = [];
  const add = (wp?: AmbientWallpaper) => {
    const url = wp?.url?.trim();
    if (!url || seen.has(url)) return;
    seen.add(url);
    merged.push({ ...wp!, url });
  };
  for (const wp of normalizeWallpapers(configured)) add(wp);
  if (customUrl) add({ url: customUrl, title: "", source: "Custom" });
  for (const wp of snapshotWallpapers ?? []) add(wp);
  for (const wp of payloadWallpapers ?? []) add(wp);
  if (merged.length < 2) {
    for (const wp of FALLBACK_WALLPAPERS) add(wp);
  }
  return merged.length > 0 ? merged : FALLBACK_WALLPAPERS;
}

function parseIntMinutes(raw: unknown): number | undefined {
  if (raw === undefined || raw === null || typeof raw === "boolean") return undefined;
  const num = typeof raw === "number" ? raw : Number(String(raw).trim().replace(",", "."));
  return Number.isFinite(num) ? Math.round(num) : undefined;
}

function extractDelayMinutes(
  hass: HassLike | undefined,
  commuteEntity: string | undefined,
  delayMinutesEntity: string | undefined,
  departuresEntity: string | undefined
): number {
  const fromDedicated = parseIntMinutes(readStateValue(hass, delayMinutesEntity));
  if (fromDedicated !== undefined) return Math.max(0, fromDedicated);
  for (const eid of [commuteEntity, departuresEntity]) {
    if (!eid || !hass?.states) continue;
    const attrs = hass.states[eid]?.attributes;
    if (!attrs) continue;
    for (const k of ["delay_minutes", "delayDeparture", "delay"]) {
      const parsed = parseIntMinutes(attrs[k]);
      if (parsed !== undefined) return Math.max(0, parsed);
    }
    const deps = attrs.next_departures;
    if (Array.isArray(deps) && deps.length > 0 && deps[0] && typeof deps[0] === "object") {
      const first = deps[0] as Record<string, unknown>;
      for (const k of ["delay", "delayDeparture", "dep_delay"]) {
        const parsed = parseIntMinutes(first[k]);
        if (parsed !== undefined) return Math.max(0, parsed);
      }
    }
  }
  return 0;
}

export function buildAmbientSnapshot(
  cfg: AmbientCardConfig,
  hass: HassLike | undefined,
  now: Date,
  manualOverride?: string,
  extraMediaEntities: string[] = []
): AmbientSnapshot {
  const browserLocale = typeof navigator !== "undefined" ? navigator.language : undefined;
  const isDe = isGermanLocale(cfg.locale ?? hass?.language ?? browserLocale);
  const media = getActiveMedia(hass, cfg.media_entities ?? [], extraMediaEntities, now.getTime());
  const { warning, hasWarning } = resolveWarningText(hass, cfg.warning_entity, isDe);

  const powerEntity = cfg.power_entity ?? cfg.energy_entity;
  const energyVal = readStateValue(hass, powerEntity);
  const energyUnit = powerEntity
    ? String(hass?.states[powerEntity]?.attributes?.unit_of_measurement ?? "W")
    : "W";
  const energyNum = energyVal !== undefined && !Number.isNaN(Number(energyVal))
    ? Math.round(Number(energyVal))
    : null;

  const manual = resolveEffectiveMode(cfg, hass, manualOverride);
  const { scenario, isAuto } = resolveActiveScenario({
    manual,
    hasMedia: media !== null,
    hasWarning,
    hour: now.getHours(),
    powerWatts: energyNum ?? 0,
  });

  const weatherState = cfg.weather_entity ? hass?.states[cfg.weather_entity] : undefined;
  let weather: AmbientSnapshot["weather"];
  if (weatherState && weatherState.state !== "unknown" && weatherState.state !== "unavailable") {
    const [icon, label] = formatWeatherCondition(weatherState.state, isDe);
    const locationLabel =
      cfg.location_label ??
      (typeof weatherState.attributes?.friendly_name === "string"
        ? weatherState.attributes.friendly_name
        : "");
    weather = {
      temp:
        typeof weatherState.attributes?.temperature === "number" ||
        typeof weatherState.attributes?.temperature === "string"
          ? weatherState.attributes.temperature
          : undefined,
      state: weatherState.state,
      condition:
        typeof weatherState.attributes?.condition === "string"
          ? weatherState.attributes.condition
          : undefined,
      icon,
      label,
      locationLabel,
    };
  }

  const rainEntity = cfg.rain_entity ?? cfg.precipitation_entity;
  const rainVal = readStateValue(hass, rainEntity);
  const rainUnit = rainEntity
    ? String(hass?.states[rainEntity]?.attributes?.unit_of_measurement ?? "%")
    : "%";

  const commuteEntity = cfg.commute_entity ?? cfg.transit_entities?.[0];
  const commuteVal = readStateValue(hass, commuteEntity)?.trim();
  const commuteUnit = commuteEntity
    ? String(hass?.states[commuteEntity]?.attributes?.unit_of_measurement ?? "").trim()
    : "";
  const delayMinutes = extractDelayMinutes(
    hass,
    commuteEntity,
    cfg.commute_delay_minutes_entity,
    cfg.commute_departures_entity
  );
  const delayed = isFlagOn(hass, cfg.commute_delay_entity) || delayMinutes > 2;
  const cancelled = isFlagOn(hass, cfg.commute_cancel_entity);
  const targetLabel = (cfg.commute_target_label ?? cfg.commute_label ?? "").trim() || (isDe ? "Pendeln" : "Commute");
  let commute: AmbientSnapshot["commute"];
  if (commuteVal !== undefined || delayed || cancelled) {
    const minutes = parseIntMinutes(commuteVal);
    const base = minutes !== undefined
      ? `→ ${targetLabel}: ${minutes} min`
      : commuteVal
        ? `→ ${targetLabel}: ${commuteVal}${commuteUnit ? ` ${commuteUnit}` : ""}`
        : `→ ${targetLabel}`;
    const formatted = cancelled
      ? `${base} · ${isDe ? "Ausfall" : "Cancelled"}`
      : delayMinutes > 2
        ? `${base} (+${delayMinutes})`
        : base;
    commute = {
      value: commuteVal ?? (cancelled ? "Cancelled" : "Delayed"),
      unit: commuteUnit,
      formatted,
      delayed,
      cancelled,
      delayMinutes,
    };
  }

  const calendarEvents = getSortedCalendarEvents(
    hass,
    cfg.calendar_entities ?? [],
    now,
    isDe
  );
  const firstCal = calendarEvents[0];
  const activeLights = getActiveLights(hass, cfg.excluded_lights ?? []);

  return {
    weather,
    rain: rainVal !== undefined ? { value: rainVal, unit: rainUnit } : undefined,
    warning,
    hasWarning,
    commute,
    energy: energyVal !== undefined ? { value: energyVal, unit: energyUnit, watts: energyNum } : undefined,
    media,
    calendar: firstCal ? { title: firstCal.title, startTime: firstCal.subtitle } : undefined,
    calendarEvents,
    activeLights,
    lightsCount: activeLights.length,
    scenario,
    isAuto,
    updatedAt: now.getTime(),
  };
}

export function buildInsightCards(
  snap: AmbientSnapshot,
  payload: AmbientScreensaverPayload | undefined,
  isDe: boolean,
  commuteLabel?: string
): AmbientInsightCard[] {
  const items: AmbientInsightCard[] = [];
  if (snap.hasWarning && snap.warning) {
    items.push({
      category: isDe ? "WETTERWARNUNG" : "WEATHER WARNING",
      icon: "⚠️",
      title: snap.warning,
      subtitle: isDe
        ? "Aktuelle Warnlage aktiv · QR für Details"
        : "Active weather warning · Scan QR for details",
      accent_hex: "oklch(0.66 0.21 25)",
      qr_url: "https://www.wettergefahren.de/",
    });
  }
  for (const raw of payload?.insights ?? []) {
    const qr =
      raw.qr_url ??
      (raw.category?.toUpperCase().includes("NEWS")
        ? isDe
          ? "https://news.google.com/?hl=de&gl=DE&ceid=DE:de"
          : "https://news.google.com/"
        : undefined);
    items.push(qr ? { ...raw, qr_url: qr } : raw);
  }
  const timedCal = snap.calendarEvents.filter((c) => !c.isAllDay);
  const allDayCal = snap.calendarEvents.filter((c) => c.isAllDay);
  items.splice(Math.min(items.length, 1), 0, ...timedCal);
  items.push(...allDayCal);

  if (!items.length) {
    items.push({
      category: "SMART HOME AMBIENT",
      icon: "✨",
      title: isDe ? "Home Assistant Live" : "Home Assistant Live",
      subtitle: isDe
        ? "Bereit für Wetter, Pendeln, Medien und Briefings."
        : "Ready for weather, commute, media, and briefings.",
      accent_hex: "oklch(0.75 0.14 235)",
    });
  }
  return items;
}

export function buildKpis(
  snap: AmbientSnapshot,
  payload: AmbientScreensaverPayload | undefined,
  opts: { showSmarthome: boolean; showMedia: boolean; isDe: boolean }
): { pinned: string[]; secondary: string[] } {
  const pinned: string[] = [];
  if (opts.showSmarthome) {
    if (snap.energy) {
      const displayVal = snap.energy.watts !== null && snap.energy.unit === "W"
        ? `${snap.energy.watts} W`
        : `${snap.energy.value} ${snap.energy.unit}`.trim();
      pinned.push(`⚡ ${displayVal}`);
    }
    const lightWord = opts.isDe
      ? snap.lightsCount === 1 ? "Licht" : "Lichter"
      : snap.lightsCount === 1 ? "Light" : "Lights";
    pinned.push(`💡 ${snap.lightsCount} ${lightWord}`);
  }
  if (snap.commute?.formatted) {
    pinned.push(`🚆 ${snap.commute.formatted}`);
  }
  if (opts.showMedia && snap.media) {
    pinned.push(`🎵 ${snap.media.title.slice(0, 26)}`);
  }

  const secondary: string[] = [];
  const skipPrefixes = ["⚡", "💡", "🚆", "🎵"];
  for (const k of payload?.kpis ?? []) {
    if (!skipPrefixes.some((p) => k.startsWith(p)) && !secondary.includes(k)) {
      secondary.push(k);
    }
  }
  return { pinned, secondary };
}
