import type { HassLike } from "../../types";
import {
  type MediaInfo,
  type TvScenario,
  getActiveLights,
  getActiveMedia,
  resolveActiveScenario,
} from "./ambient-scenarios";

export interface AmbientCardConfig {
  title?: string;
  locale?: string;
  mode?: string;
  weather_entity?: string;
  rain_entity?: string;
  precipitation_entity?: string;
  warning_entity?: string;
  commute_entity?: string;
  commute_delay_entity?: string;
  commute_cancel_entity?: string;
  power_entity?: string;
  energy_entity?: string;
  transit_entities?: string[];
  media_entities?: string[];
  calendar_entities?: string[];
  excluded_lights?: string[];
  mode_helper_entity?: string;
  wallpapers?: string[];
  wallpaper_interval_sec?: number;
  show_seconds?: boolean;
  dim_level?: number;
  refresh_sec?: number;
}

export interface AmbientSnapshot {
  weather?: { temp?: string | number; state: string; condition?: string };
  rain?: { value: string; unit: string };
  warning?: string;
  hasWarning: boolean;
  commute?: { value: string; unit: string; delayed: boolean; cancelled: boolean };
  energy?: { value: string; unit: string };
  media: MediaInfo | null;
  calendar?: { title: string; startTime?: string };
  lightsCount: number;
  scenario: TvScenario;
  updatedAt: number;
}

export const OFFLINE_EVENT_NAME = "faserf-ha-offline-change";
export const OFFLINE_PILL_TEXT = "HA startet neu / nicht erreichbar (letzter Stand)";

export function readStateValue(hass: HassLike | undefined, entityId?: string): string | undefined {
  if (!entityId || !hass) return undefined;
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
  hass?: HassLike
): string | undefined {
  const helperMode = readStateValue(hass, cfg.mode_helper_entity);
  if (helperMode && helperMode !== "auto") return helperMode;
  if (cfg.mode && cfg.mode !== "auto") return cfg.mode;
  return undefined;
}

export function buildAmbientSnapshot(
  cfg: AmbientCardConfig,
  hass: HassLike | undefined,
  now: Date
): AmbientSnapshot {
  const media = getActiveMedia(hass, cfg.media_entities ?? []);
  const warning = readStateValue(hass, cfg.warning_entity);
  const warningNorm = warning?.toLowerCase();
  const hasWarning = Boolean(
    warning && warningNorm !== "0" && warningNorm !== "none" && warningNorm !== "off"
  );
  const manual = resolveEffectiveMode(cfg, hass);
  const { scenario } = resolveActiveScenario({
    manual,
    hasMedia: media !== null,
    hasWarning,
    hour: now.getHours(),
  });

  const weatherState = cfg.weather_entity ? hass?.states[cfg.weather_entity] : undefined;
  const weather =
    weatherState && weatherState.state !== "unknown" && weatherState.state !== "unavailable"
      ? {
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
        }
      : undefined;

  const rainEntity = cfg.rain_entity ?? cfg.precipitation_entity;
  const rainVal = readStateValue(hass, rainEntity);
  const rainUnit = rainEntity
    ? String(hass?.states[rainEntity]?.attributes?.unit_of_measurement ?? "%")
    : "%";

  const powerEntity = cfg.power_entity ?? cfg.energy_entity;
  const energyVal = readStateValue(hass, powerEntity);
  const energyUnit = powerEntity
    ? String(hass?.states[powerEntity]?.attributes?.unit_of_measurement ?? "W")
    : "W";

  const commuteEntity = cfg.commute_entity ?? cfg.transit_entities?.[0];
  const commuteVal = readStateValue(hass, commuteEntity);
  const commuteUnit = commuteEntity
    ? String(hass?.states[commuteEntity]?.attributes?.unit_of_measurement ?? "")
    : "";
  const delayed = isFlagOn(hass, cfg.commute_delay_entity);
  const cancelled = isFlagOn(hass, cfg.commute_cancel_entity);
  const commute =
    commuteVal !== undefined || delayed || cancelled
      ? {
          value: commuteVal ?? (cancelled ? "Cancelled" : "Delayed"),
          unit: commuteUnit,
          delayed,
          cancelled,
        }
      : undefined;

  let calendar: AmbientSnapshot["calendar"];
  for (const id of cfg.calendar_entities ?? []) {
    const st = hass?.states[id];
    if (!st || st.state === "unknown" || st.state === "unavailable") continue;
    const msg = typeof st.attributes?.message === "string" ? st.attributes.message : undefined;
    if (st.state === "on" || msg) {
      calendar = {
        title: msg ?? String(st.attributes?.friendly_name ?? id),
        startTime:
          typeof st.attributes?.start_time === "string" ? st.attributes.start_time : undefined,
      };
      break;
    }
  }

  return {
    weather,
    rain: rainVal !== undefined ? { value: rainVal, unit: rainUnit } : undefined,
    warning,
    hasWarning,
    commute,
    energy: energyVal !== undefined ? { value: energyVal, unit: energyUnit } : undefined,
    media,
    calendar,
    lightsCount: getActiveLights(hass, cfg.excluded_lights ?? []).length,
    scenario,
    updatedAt: now.getTime(),
  };
}
