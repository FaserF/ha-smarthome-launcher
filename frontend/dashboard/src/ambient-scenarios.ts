import type { HassLike } from "../../types";

export type TvScenario = "ambient" | "media" | "morning" | "night-clock" | "energy" | "news";

export const SCENARIO_CYCLE: TvScenario[] = [
  "ambient",
  "media",
  "morning",
  "night-clock",
  "energy",
  "news",
];

export const SCENARIO_LABELS: Record<TvScenario, string> = {
  ambient: "AMBIENT",
  media: "MEDIA",
  morning: "MORNING",
  "night-clock": "NIGHT",
  energy: "ENERGY",
  news: "NEWS",
};

export interface MediaInfo {
  entity_id: string;
  title: string;
  artist: string;
  state: string;
  picture?: string;
}

export function getActiveMedia(
  hass: HassLike | undefined,
  entityIds: string[]
): MediaInfo | null {
  if (!hass || !entityIds.length) return null;
  for (const id of entityIds) {
    const st = hass.states[id];
    if (!st) continue;
    if (st.state === "playing" || st.state === "paused") {
      return {
        entity_id: id,
        title: String(st.attributes.media_title ?? st.attributes.friendly_name ?? id),
        artist: String(st.attributes.media_artist ?? ""),
        state: st.state,
        picture: typeof st.attributes.entity_picture === "string"
          ? st.attributes.entity_picture
          : undefined,
      };
    }
  }
  return null;
}

export function getActiveLights(
  hass: HassLike | undefined,
  excluded: string[] = []
): string[] {
  if (!hass) return [];
  const skip = new Set(excluded.map((e) => e.toLowerCase()));
  return Object.entries(hass.states)
    .filter(([id, st]) => id.startsWith("light.") && st.state === "on" && !skip.has(id.toLowerCase()))
    .map(([, st]) => stName(st));
}

function stName(st: { entity_id: string; attributes: Record<string, unknown> }): string {
  return typeof st.attributes.friendly_name === "string"
    ? st.attributes.friendly_name
    : st.entity_id;
}

export function resolveActiveScenario(params: {
  manual?: string;
  hasMedia: boolean;
  hasWarning: boolean;
  hour: number;
}): { scenario: TvScenario; isAuto: boolean } {
  if (params.manual && SCENARIO_CYCLE.includes(params.manual as TvScenario)) {
    return { scenario: params.manual as TvScenario, isAuto: false };
  }
  if (params.hasWarning) return { scenario: "ambient", isAuto: true };
  if (params.hasMedia) return { scenario: "media", isAuto: true };
  if (params.hour >= 23 || params.hour < 6) return { scenario: "night-clock", isAuto: true };
  if (params.hour >= 6 && params.hour < 10) return { scenario: "morning", isAuto: true };
  return { scenario: "ambient", isAuto: true };
}
