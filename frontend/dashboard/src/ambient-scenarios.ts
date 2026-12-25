import type { AmbientInsightCard, HassLike } from "../../types";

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
  media: "MEDIA PLAYBACK",
  morning: "MORNING",
  "night-clock": "NIGHT CLOCK",
  energy: "ENERGY",
  news: "NEWS & BRIEFING",
};

const SCENARIO_LABELS_DE: Record<TvScenario, string> = {
  ambient: "AMBIENT",
  media: "MEDIA PLAYBACK",
  morning: "MORGEN & PENDELN",
  "night-clock": "NACHTUHR",
  energy: "ENERGIE & HAUS",
  news: "NEWS & BRIEFING",
};

export function getScenarioLabel(scenario: TvScenario, isDe: boolean): string {
  return (isDe ? SCENARIO_LABELS_DE : SCENARIO_LABELS)[scenario];
}

export interface MediaInfo {
  entity_id: string;
  title: string;
  artist: string;
  subtitle: string;
  source: string;
  state: string;
  picture?: string;
  backdrop?: string;
  progressPct: number;
  positionSec: number;
  durationSec: number;
}

export const PAUSED_GRACE_MS = 5 * 60 * 1000;

export function formatMediaTime(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds || 0));
  const hrs = Math.floor(safe / 3600);
  const mins = Math.floor((safe % 3600) / 60);
  const secs = safe % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return hrs > 0 ? `${hrs}:${pad(mins)}:${pad(secs)}` : `${pad(mins)}:${pad(secs)}`;
}

type QrGeneratorFn = (typeNumber: number, errorCorrectionLevel: string) => {
  addData(data: string): void;
  make(): void;
  createDataURL(cellSize?: number, margin?: number): string;
};

const _qrCache = new Map<string, string>();

export function buildQrDataUrl(url: string | undefined): string {
  if (!url || !/^https?:\/\//i.test(url)) return "";
  const hit = _qrCache.get(url);
  if (hit) return hit;
  try {
    const g = globalThis as { qrcode?: QrGeneratorFn; __smarthomeQr?: QrGeneratorFn };
    const qrFn = g.qrcode ?? g.__smarthomeQr;
    if (typeof qrFn !== "function") return "";
    const qr = qrFn(0, "M");
    qr.addData(url);
    qr.make();
    const dataUrl = qr.createDataURL(3, 2);
    if (_qrCache.size > 40) _qrCache.clear();
    _qrCache.set(url, dataUrl);
    return dataUrl;
  } catch {
    return "";
  }
}

function isWithinPausedGrace(
  st: { attributes?: Record<string, unknown>; last_changed?: string; last_updated?: string },
  nowMs: number
): boolean {
  const attr = st.attributes ?? {};
  const rawTs =
    (typeof attr.paused_at === "string" && attr.paused_at) ||
    (typeof attr.media_position_updated_at === "string" && attr.media_position_updated_at) ||
    st.last_changed ||
    st.last_updated;
  if (!rawTs) return true;
  const ts = Date.parse(rawTs);
  if (Number.isNaN(ts)) return true;
  return nowMs - ts <= PAUSED_GRACE_MS;
}

function buildMediaInfo(
  id: string,
  st: { state: string; attributes?: Record<string, unknown> }
): MediaInfo {
  const attr = st.attributes ?? {};
  const title = String(attr.media_title ?? attr.friendly_name ?? id);
  const artist = typeof attr.media_artist === "string" ? attr.media_artist.trim() : "";
  const series =
    typeof attr.media_series_title === "string"
      ? attr.media_series_title.trim()
      : typeof attr.series_title === "string"
        ? attr.series_title.trim()
        : "";
  const subParts = [series, artist, attr.media_album_name].filter(
    (x): x is string => typeof x === "string" && x.trim().length > 0
  );
  const dur = Math.max(0, Math.floor(Number(attr.media_duration ?? 0) || 0));
  const pos = Math.max(0, Math.floor(Number(attr.media_position ?? 0) || 0));
  const progressPct = dur > 0 ? Math.min(100, Math.max(0, (pos / dur) * 100)) : 0;
  const picture =
    typeof attr.entity_picture === "string" && attr.entity_picture.trim()
      ? attr.entity_picture.trim()
      : typeof attr.entity_picture_local === "string" && attr.entity_picture_local.trim()
        ? attr.entity_picture_local.trim()
        : undefined;
  const backdrop =
    typeof attr.entity_picture_local === "string" && attr.entity_picture_local.trim()
      ? attr.entity_picture_local.trim()
      : picture;
  return {
    entity_id: id,
    title,
    artist,
    subtitle: subParts.join(" • ") || String(attr.app_name ?? attr.friendly_name ?? ""),
    source: String(attr.app_name ?? attr.source ?? attr.friendly_name ?? id.replace("media_player.", "")),
    state: st.state,
    picture,
    backdrop,
    progressPct,
    positionSec: pos,
    durationSec: dur,
  };
}

export function getActiveMedia(
  hass: HassLike | undefined,
  entityIds: string[],
  extraEntityIds: string[] = [],
  nowMs: number = Date.now()
): MediaInfo | null {
  const seen = new Set<string>();
  const ordered: string[] = [];
  for (const raw of [...extraEntityIds, ...entityIds]) {
    const id = typeof raw === "string" ? raw.trim() : "";
    if (id && !seen.has(id)) {
      seen.add(id);
      ordered.push(id);
    }
  }
  if (!hass?.states || !ordered.length) return null;
  let pausedCandidate: { id: string; st: HassLike["states"][string] } | null = null;
  for (const id of ordered) {
    const st = hass.states[id];
    if (!st) continue;
    if (st.state === "playing") {
      return buildMediaInfo(id, st);
    }
    if (st.state === "paused" && !pausedCandidate && isWithinPausedGrace(st, nowMs)) {
      pausedCandidate = { id, st };
    }
  }
  return pausedCandidate ? buildMediaInfo(pausedCandidate.id, pausedCandidate.st) : null;
}

export function isEntityHidden(hass: HassLike | undefined, entityId: string): boolean {
  const reg = hass?.entities?.[entityId];
  return Boolean(reg?.hidden || reg?.hidden_by);
}

export function getActiveLights(
  hass: HassLike | undefined,
  excluded: string[] = []
): string[] {
  if (!hass?.states) return [];
  const skip = new Set(excluded.map((e) => e.toLowerCase()));
  return Object.entries(hass.states)
    .filter(([id, st]) => {
      if (!id.startsWith("light.") || st.state !== "on") return false;
      if (skip.has(id.toLowerCase())) return false;
      if (isEntityHidden(hass, id)) return false;
      if (id.endsWith("_all") || id.includes("_segment_")) return false;
      return true;
    })
    .map(([id, st]) =>
      typeof st.attributes?.friendly_name === "string"
        ? st.attributes.friendly_name
        : id.replace("light.", "")
    );
}

const WASTE_KEYWORDS = [
  "restmüll",
  "restmuell",
  "gelber sack",
  "gelbe tonne",
  "papier",
  "papiertonne",
  "biomüll",
  "biomuell",
  "biotonne",
  "müll",
  "muell",
  "abfuhr",
  "sperrmüll",
  "tonne",
  "trash",
  "waste",
  "recycling",
];

function isWasteEvent(title: string): boolean {
  const lower = title.trim().toLowerCase();
  return WASTE_KEYWORDS.some((kw) => lower.includes(kw));
}

function isSameDay(aMs: number, b: Date): boolean {
  const a = new Date(aMs);
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

export function formatCalendarDate(
  rawStart: string,
  allDayFlag = false,
  isDe = false
): { label: string; isAllDay: boolean; sortMs: number } {
  const s = rawStart.trim();
  if (!s) return { label: "", isAllDay: allDayFlag, sortMs: Number.MAX_SAFE_INTEGER };
  const dateOnlyMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  const dtMatch = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?/.exec(s);
  if (dateOnlyMatch) {
    const [, y, m, d] = dateOnlyMatch;
    const sortMs = new Date(Number(y), Number(m) - 1, Number(d)).getTime();
    return { label: isDe ? `${d}.${m}.${y}` : `${y}-${m}-${d}`, isAllDay: true, sortMs };
  }
  if (dtMatch) {
    const [, y, m, d, hh, mm] = dtMatch;
    const isMidnight = hh === "00" && mm === "00";
    const isAllDay = allDayFlag || isMidnight;
    const sortMs = new Date(Number(y), Number(m) - 1, Number(d), Number(hh), Number(mm)).getTime();
    const datePart = isDe ? `${d}.${m}.${y}` : `${y}-${m}-${d}`;
    const timePart = isDe ? `${hh}:${mm} Uhr` : `${hh}:${mm}`;
    return {
      label: isAllDay ? datePart : `${datePart} · ${timePart}`,
      isAllDay,
      sortMs,
    };
  }
  return { label: s, isAllDay: allDayFlag, sortMs: Number.MAX_SAFE_INTEGER };
}

export interface SortedCalendarInsight extends AmbientInsightCard {
  isAllDay: boolean;
  sortMs: number;
}

export function getSortedCalendarEvents(
  hass: HassLike | undefined,
  calendarEntities: string[],
  now: Date = new Date(),
  isDe = false
): SortedCalendarInsight[] {
  if (!hass?.states || !calendarEntities.length) return [];
  const tomorrow = new Date(now);
  tomorrow.setDate(now.getDate() + 1);
  const hour = now.getHours();
  const events: SortedCalendarInsight[] = [];

  for (const calId of calendarEntities) {
    const st = hass.states[calId];
    const msg = st?.attributes?.message;
    if (!st || st.state === "unknown" || st.state === "unavailable") continue;
    if (typeof msg !== "string" || !msg.trim()) continue;
    const title = msg.trim();
    const rawStart = typeof st.attributes?.start_time === "string" ? st.attributes.start_time : "";
    const allDayFlag = Boolean(st.attributes?.all_day);
    const { label, isAllDay, sortMs } = formatCalendarDate(rawStart, allDayFlag, isDe);
    const waste = isWasteEvent(title);
    if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, now) && hour >= 9) {
      continue;
    }
    const desc = typeof st.attributes?.description === "string" ? st.attributes.description.trim() : "";
    const loc = typeof st.attributes?.location === "string" ? st.attributes.location.trim() : "";
    const extra = [desc, loc].filter(Boolean).join(" · ");
    let category = isAllDay
      ? isDe ? "KALENDER • GANZTÄGIG" : "CALENDAR • ALL DAY"
      : isDe ? "KALENDER" : "CALENDAR";
    let subtitle = [label || calId.replace("calendar.", ""), extra].filter(Boolean).join(" · ");
    let accent_hex = "oklch(0.76 0.14 295)";

    if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, now) && hour < 9) {
      category = isDe ? "HEUTE FRÜH • ABFUHR" : "TODAY MORNING • PICKUP";
      subtitle = isDe ? `Abholung heute Morgen · ${label}` : `Pickup this morning · ${label}`;
      accent_hex = "oklch(0.72 0.18 45)";
    } else if (waste && sortMs !== Number.MAX_SAFE_INTEGER && isSameDay(sortMs, tomorrow) && hour >= 17) {
      category = isDe ? "MORGEN FRÜH • ABFUHR" : "TOMORROW • PICKUP";
      subtitle = isDe ? `Tonne rausstellen · ${label}` : `Put bin out · ${label}`;
      accent_hex = "oklch(0.76 0.16 55)";
    }
    events.push({ category, icon: "📅", title, subtitle, accent_hex, isAllDay, sortMs });
  }

  events.sort((a, b) => {
    if (a.isAllDay !== b.isAllDay) return a.isAllDay ? 1 : -1;
    return a.sortMs - b.sortMs;
  });
  return events;
}

export function resolveActiveScenario(params: {
  manual?: string;
  hasMedia: boolean;
  hasWarning: boolean;
  hour: number;
  powerWatts?: number;
  appliancesCount?: number;
}): { scenario: TvScenario; isAuto: boolean } {
  if (params.manual && params.manual !== "auto" && SCENARIO_CYCLE.includes(params.manual as TvScenario)) {
    return { scenario: params.manual as TvScenario, isAuto: false };
  }
  if (params.hasWarning) return { scenario: "ambient", isAuto: true };
  if (params.hasMedia) return { scenario: "media", isAuto: true };
  if (params.hour >= 23 || params.hour < 6) return { scenario: "night-clock", isAuto: true };
  if ((params.appliancesCount ?? 0) > 0 || (params.powerWatts ?? 0) >= 1800) {
    return { scenario: "energy", isAuto: true };
  }
  if (params.hour >= 6 && params.hour < 10) return { scenario: "morning", isAuto: true };
  return { scenario: "ambient", isAuto: true };
}
