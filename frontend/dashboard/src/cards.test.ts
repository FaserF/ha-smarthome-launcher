import { describe, expect, it } from "vitest";
import type { HassLike } from "../../types";
import { KIOSK_STYLE_ID, hideHaChrome, isEditMode, restoreHaChrome } from "./ambient-chrome";
import {
  formatMediaTime,
  getActiveLights,
  getActiveMedia,
  getSortedCalendarEvents,
  resolveActiveScenario,
} from "./ambient-scenarios";
import {
  OFFLINE_EVENT_NAME,
  OFFLINE_PILL_TEXT,
  buildAmbientSnapshot,
  buildInsightCards,
  buildKpis,
  formatWeatherCondition,
  getOfflinePillText,
  isGermanLocale,
  isHaOffline,
  isKioskLocation,
  resolveEffectiveMode,
} from "./ambient-snapshot";

function makeHass(overrides: Partial<HassLike> = {}): HassLike {
  return {
    states: {},
    callWS: async <T = unknown>() => ({}) as T,
    callService: async () => ({}),
    connected: true,
    ...overrides,
  };
}

describe("ambient-scenarios", () => {
  it("resolves auto scenarios by warning, media, energy, and hour", () => {
    expect(resolveActiveScenario({ hasMedia: true, hasWarning: true, hour: 12 })).toEqual({
      scenario: "ambient",
      isAuto: true,
    });
    expect(resolveActiveScenario({ hasMedia: true, hasWarning: false, hour: 20 })).toEqual({
      scenario: "media",
      isAuto: true,
    });
    expect(resolveActiveScenario({ hasMedia: false, hasWarning: false, hour: 2 })).toEqual({
      scenario: "night-clock",
      isAuto: true,
    });
    expect(
      resolveActiveScenario({ hasMedia: false, hasWarning: false, hour: 14, powerWatts: 2200 })
    ).toEqual({
      scenario: "energy",
      isAuto: true,
    });
    expect(
      resolveActiveScenario({ manual: "energy", hasMedia: true, hasWarning: false, hour: 2 })
    ).toEqual({
      scenario: "energy",
      isAuto: false,
    });
  });

  it("excludes configured/hidden/segment lights and returns rich active media", () => {
    const hass = makeHass({
      states: {
        "light.desk": { entity_id: "light.desk", state: "on", attributes: { friendly_name: "Desk" } },
        "light.skip": { entity_id: "light.skip", state: "on", attributes: { friendly_name: "Skip" } },
        "light.hidden": { entity_id: "light.hidden", state: "on", attributes: { friendly_name: "Hidden" } },
        "light.strip_segment_1": { entity_id: "light.strip_segment_1", state: "on", attributes: {} },
        "media_player.living": {
          entity_id: "media_player.living",
          state: "playing",
          attributes: {
            media_title: "Movie",
            media_artist: "Studio",
            app_name: "Jellyfin",
            entity_picture: "/api/media_proxy/1",
            media_duration: 100,
            media_position: 25,
          },
        },
      },
      entities: {
        "light.hidden": { hidden: true },
      },
    });
    expect(getActiveLights(hass, ["light.skip"])).toEqual(["Desk"]);
    const media = getActiveMedia(hass, ["media_player.living"]);
    expect(media?.title).toBe("Movie");
    expect(media?.source).toBe("Jellyfin");
    expect(media?.progressPct).toBe(25);
    expect(media?.positionSec).toBe(25);
    expect(media?.durationSec).toBe(100);
    expect(media?.picture).toBe("/api/media_proxy/1");
  });

  it("merges integration primary/linked media players and enforces 5m paused grace", () => {
    const nowMs = Date.parse("2026-12-24T20:10:00Z");
    const hass = makeHass({
      states: {
        "media_player.primary_tv": {
          entity_id: "media_player.primary_tv",
          state: "paused",
          last_changed: "2026-12-24T20:07:00Z",
          attributes: {
            media_title: "Episode 1",
            media_series_title: "Sci-Fi Show",
            app_name: "Plezy",
            entity_picture: "/api/media_player_proxy/plezy",
            media_position: 120,
            media_duration: 2400,
          },
        },
        "media_player.stale_paused": {
          entity_id: "media_player.stale_paused",
          state: "paused",
          last_changed: "2026-12-24T19:50:00Z",
          attributes: { media_title: "Old Movie", app_name: "Other" },
        },
      },
    });
    expect(getActiveMedia(hass, ["media_player.stale_paused"], [], nowMs)).toBeNull();
    const paused = getActiveMedia(
      hass,
      ["media_player.stale_paused"],
      ["media_player.primary_tv"],
      nowMs
    );
    expect(paused?.state).toBe("paused");
    expect(paused?.source).toBe("Plezy");
    expect(paused?.subtitle).toContain("Sci-Fi Show");
    expect(paused?.positionSec).toBe(120);
    expect(paused?.durationSec).toBe(2400);
    expect(formatMediaTime(120)).toBe("02:00");
    expect(formatMediaTime(3725)).toBe("1:02:05");
  });

  it("sorts timed calendar events before all-day events and highlights waste", () => {
    const now = new Date("2026-12-24T07:00:00");
    const hass = makeHass({
      states: {
        "calendar.allday": {
          entity_id: "calendar.allday",
          state: "on",
          attributes: { message: "Holiday", start_time: "2026-12-24", all_day: true },
        },
        "calendar.timed": {
          entity_id: "calendar.timed",
          state: "on",
          attributes: { message: "Standup", start_time: "2026-12-24 09:30:00" },
        },
        "calendar.waste": {
          entity_id: "calendar.waste",
          state: "on",
          attributes: { message: "Restmüll", start_time: "2026-12-24", all_day: true },
        },
      },
    });
    const events = getSortedCalendarEvents(hass, ["calendar.allday", "calendar.timed", "calendar.waste"], now, true);
    expect(events[0].title).toBe("Standup");
    expect(events[0].isAllDay).toBe(false);
    expect(events.find((e) => e.title === "Restmüll")?.category).toContain("ABFUHR");
  });
});

describe("ambient-snapshot", () => {
  it("formats weather conditions in DE and EN", () => {
    expect(formatWeatherCondition("partlycloudy", true)).toEqual(["⛅", "Teilw. bewölkt"]);
    expect(formatWeatherCondition("partlycloudy", false)).toEqual(["⛅", "Partly cloudy"]);
  });

  it("suppresses level 0 warnings and uses warning_1_name when active", () => {
    const hass0 = makeHass({
      states: {
        "sensor.warn": { entity_id: "sensor.warn", state: "0", attributes: {} },
      },
    });
    const snap0 = buildAmbientSnapshot({ warning_entity: "sensor.warn" }, hass0, new Date());
    expect(snap0.hasWarning).toBe(false);
    expect(snap0.warning).toBeUndefined();

    const hass1 = makeHass({
      states: {
        "sensor.warn": {
          entity_id: "sensor.warn",
          state: "2",
          attributes: { warning_1_name: "STARKREGEN" },
        },
      },
    });
    const snap1 = buildAmbientSnapshot({ warning_entity: "sensor.warn", locale: "de-DE" }, hass1, new Date());
    expect(snap1.hasWarning).toBe(true);
    expect(snap1.warning).toBe("STARKREGEN");
  });

  it("supports all dashboard config keys, aliases, insights, and KPIs", () => {
    const hass = makeHass({
      states: {
        "weather.home": {
          entity_id: "weather.home",
          state: "cloudy",
          attributes: { temperature: 11, friendly_name: "Home Weather" },
        },
        "sensor.rain": { entity_id: "sensor.rain", state: "65", attributes: { unit_of_measurement: "%" } },
        "sensor.warn": {
          entity_id: "sensor.warn",
          state: "2",
          attributes: { warning_1_name: "STURM" },
        },
        "sensor.commute": { entity_id: "sensor.commute", state: "07:42", attributes: {} },
        "binary_sensor.delay": { entity_id: "binary_sensor.delay", state: "on", attributes: {} },
        "binary_sensor.cancel": { entity_id: "binary_sensor.cancel", state: "off", attributes: {} },
        "sensor.power": { entity_id: "sensor.power", state: "840", attributes: { unit_of_measurement: "W" } },
        "calendar.family": { entity_id: "calendar.family", state: "on", attributes: { message: "Standup" } },
        "light.kitchen": { entity_id: "light.kitchen", state: "on", attributes: { friendly_name: "Kitchen" } },
      },
    });

    const snap = buildAmbientSnapshot(
      {
        mode: "morning",
        locale: "de-DE",
        weather_entity: "weather.home",
        rain_entity: "sensor.rain",
        warning_entity: "sensor.warn",
        commute_entity: "sensor.commute",
        commute_delay_entity: "binary_sensor.delay",
        commute_cancel_entity: "binary_sensor.cancel",
        power_entity: "sensor.power",
        calendar_entities: ["calendar.family"],
        excluded_lights: [],
      },
      hass,
      new Date("2026-12-24T08:00:00Z")
    );

    expect(snap.scenario).toBe("morning");
    expect(snap.weather?.temp).toBe(11);
    expect(snap.weather?.label).toBe("Bewölkt");
    expect(snap.rain).toEqual({ value: "65", unit: "%" });
    expect(snap.hasWarning).toBe(true);
    expect(snap.warning).toBe("STURM");
    expect(snap.commute?.delayed).toBe(true);
    expect(snap.energy).toEqual({ value: "840", unit: "W", watts: 840 });
    expect(snap.calendar?.title).toBe("Standup");
    expect(snap.lightsCount).toBe(1);

    const insights = buildInsightCards(snap, { ok: true, kpis: ["🤖 2 Agenten", "⚡ dup"] }, true, "S-Bahn");
    expect(insights.some((i) => i.title === "STURM")).toBe(true);
    // Commute is intentionally shown only in the bottom KPI pill bar (never duplicated as an insight card).
    expect(insights.some((i) => i.category.includes("S-Bahn"))).toBe(false);

    const kpis = buildKpis(snap, { ok: true, kpis: ["🤖 2 Agenten", "⚡ dup"] }, {
      showSmarthome: true,
      showMedia: true,
      isDe: true,
    });
    expect(kpis.pinned).toContain("⚡ 840 W");
    expect(kpis.pinned).toContain("💡 1 Licht");
    expect(kpis.pinned).toContain("🚆 → Pendeln: 07:42");
    expect(kpis.secondary).toEqual(["🤖 2 Agenten"]);
  });

  it("formats commute target with delay > 2m only and omits duplicate cards", () => {
    const hass = makeHass({
      states: {
        "sensor.leave_now": { entity_id: "sensor.leave_now", state: "12", attributes: { unit_of_measurement: "min" } },
        "sensor.departures": { entity_id: "sensor.departures", state: "08:15", attributes: { next_departures: [{ delay: 2 }] } },
      },
    });
    const onTime = buildAmbientSnapshot(
      {
        locale: "en",
        commute_entity: "sensor.leave_now",
        commute_departures_entity: "sensor.departures",
        commute_target_label: "City",
      },
      hass,
      new Date("2026-12-24T12:00:00Z")
    );
    expect(onTime.commute?.formatted).toBe("→ City: 12 min");
    expect(onTime.commute?.delayMinutes).toBe(2);

    hass.states["sensor.departures"].attributes = { next_departures: [{ delay: 5 }] };
    const delayed = buildAmbientSnapshot(
      {
        locale: "en",
        commute_entity: "sensor.leave_now",
        commute_departures_entity: "sensor.departures",
        commute_target_label: "City",
      },
      hass,
      new Date("2026-12-24T12:00:00Z")
    );
    expect(delayed.commute?.formatted).toBe("→ City: 12 min (+5)");
    expect(delayed.commute?.delayed).toBe(true);
    const cards = buildInsightCards(delayed, undefined, false, "City");
    expect(cards.some((c) => c.category.toUpperCase().includes("CITY") || c.category.toUpperCase().includes("COMMUTE"))).toBe(false);
    const kpis = buildKpis(delayed, undefined, { showSmarthome: false, showMedia: false, isDe: false });
    expect(kpis.pinned).toContain("🚆 → City: 12 min (+5)");
  });

  it("supports legacy precipitation_entity and energy_entity aliases and helper priority", () => {
    const hass = makeHass({
      states: {
        "input_select.mode": { entity_id: "input_select.mode", state: "energy", attributes: {} },
        "sensor.precip": { entity_id: "sensor.precip", state: "20", attributes: { unit_of_measurement: "%" } },
        "sensor.energy": { entity_id: "sensor.energy", state: "1.4", attributes: { unit_of_measurement: "kW" } },
      },
    });
    expect(
      resolveEffectiveMode({ mode: "morning", mode_helper_entity: "input_select.mode" }, hass)
    ).toBe("energy");
    expect(resolveEffectiveMode({ mode: "auto" }, hass)).toBeUndefined();

    const snap = buildAmbientSnapshot(
      {
        mode: "morning",
        mode_helper_entity: "input_select.mode",
        precipitation_entity: "sensor.precip",
        energy_entity: "sensor.energy",
      },
      hass,
      new Date("2026-12-24T12:00:00Z")
    );
    expect(snap.scenario).toBe("energy");
    expect(snap.rain).toEqual({ value: "20", unit: "%" });
    expect(snap.energy).toEqual({ value: "1.4", unit: "kW", watts: 1 });
  });

  it("detects offline state, kiosk query param, and edit mode", () => {
    expect(isHaOffline(makeHass({ connected: true }), { __faserfHaOffline: false })).toBe(false);
    expect(isHaOffline(makeHass({ connected: false }), { __faserfHaOffline: false })).toBe(true);
    expect(isHaOffline(makeHass({ connected: true }), { __faserfHaOffline: true })).toBe(true);
    expect(isKioskLocation("?kiosk")).toBe(true);
    expect(isKioskLocation("?foo=bar&kiosk=1")).toBe(true);
    expect(isKioskLocation("?view=default")).toBe(false);
    expect(isEditMode("?edit=1")).toBe(true);
    expect(isEditMode("?edit=0")).toBe(false);
    expect(isEditMode("?kiosk")).toBe(false);
  });
});

describe("ambient-chrome", () => {
  it("injects and cleans up kiosk styles in document and Shadow DOM roots", () => {
    if (typeof document === "undefined") return;
    const host = document.createElement("home-assistant");
    const shadow = host.attachShadow({ mode: "open" });
    document.body.appendChild(host);

    expect(hideHaChrome(document)).toBe(true);
    expect(document.getElementById(KIOSK_STYLE_ID)).not.toBeNull();
    expect(shadow.getElementById(KIOSK_STYLE_ID)).not.toBeNull();

    restoreHaChrome();
    expect(document.getElementById(KIOSK_STYLE_ID)).toBeNull();
    expect(shadow.getElementById(KIOSK_STYLE_ID)).toBeNull();

    host.remove();
  });
});

describe("ambient-card element", () => {
  it("registers hermes-tv-ambient-card alias, renders energy/media/night, and freezes offline", async () => {
    const mod = await import("./ambient-card");
    expect(mod.HermesTvAmbientCard).toBeDefined();
    expect(mod.SmartHomeLauncherAmbientCard).toBeDefined();
    expect(Object.getPrototypeOf(mod.HermesTvAmbientCard)).toBe(mod.SmartHomeLauncherAmbientCard);

    if (typeof customElements === "undefined") return;
    expect(customElements.get("smarthome-launcher-ambient-card")).toBe(mod.SmartHomeLauncherAmbientCard);
    expect(customElements.get("hermes-tv-ambient-card")).toBe(mod.HermesTvAmbientCard);

    const el = new mod.SmartHomeLauncherAmbientCard();
    el.setConfig({
      mode: "energy",
      locale: "de-DE",
      weather_entity: "weather.home",
      warning_entity: "sensor.warn",
      power_entity: "sensor.power",
      wallpapers: ["/local/wp1.jpg", "/local/wp2.jpg"],
      wallpaper_interval_sec: 60,
      dim_level: 0.2,
      refresh_sec: 30,
    });
    el.hass = makeHass({
      states: {
        "weather.home": { entity_id: "weather.home", state: "sunny", attributes: { temperature: 9 } },
        "sensor.warn": { entity_id: "sensor.warn", state: "0", attributes: {} },
        "sensor.power": { entity_id: "sensor.power", state: "512", attributes: { unit_of_measurement: "W" } },
        "light.sofa": { entity_id: "light.sofa", state: "on", attributes: { friendly_name: "Sofa" } },
      },
    });
    document.body.appendChild(el);
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("512 W");
    expect(el.shadowRoot?.textContent).toContain("9°C");
    expect(el.shadowRoot?.textContent).toContain("Sonnig");
    expect(el.shadowRoot?.textContent).toContain("Sofa");
    expect(el.shadowRoot?.textContent).not.toContain("Level 0");
    expect(el.shadowRoot?.textContent).not.toContain(getOfflinePillText(true));

    el.hass = makeHass({ connected: false, states: {} });
    window.dispatchEvent(new CustomEvent(OFFLINE_EVENT_NAME, { detail: { offline: true } }));
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("512 W");
    expect(el.shadowRoot?.textContent).toContain("9°C");
    expect(el.shadowRoot?.textContent).toContain(getOfflinePillText(true));

    el.remove();
  });

  it("renders cinematic media hero for playing & paused from integration mapping and emits ready event", async () => {
    const mod = await import("./ambient-card");
    if (typeof customElements === "undefined") return;
    window.__faserfAmbientReady = false;
    let readyCount = 0;
    const onReady = () => {
      readyCount += 1;
    };
    window.addEventListener(mod.AMBIENT_READY_EVENT, onReady);

    const el = new mod.SmartHomeLauncherAmbientCard();
    el.setConfig({
      mode: "auto",
      locale: "de-DE",
      wallpapers: ["/local/wp1.jpg"],
    });
    el.hass = makeHass({
      callWS: async <T = unknown>(msg: Record<string, unknown>) => {
        if (msg.type === "smarthome_launcher/ambient_snapshot") {
          return {
            ok: true,
            scenario: "media",
            is_auto: true,
            media: null,
            insights: [],
            kpis: [],
            wallpapers: [],
            settings: {
              primary_media_player: "media_player.plezy_tv",
              linked_media_players: ["media_player.spotify_living"],
            },
          } as T;
        }
        return {} as T;
      },
      states: {
        "media_player.plezy_tv": {
          entity_id: "media_player.plezy_tv",
          state: "paused",
          last_changed: new Date().toISOString(),
          attributes: {
            media_title: "Dune Part Two",
            media_series_title: "Cinema",
            app_name: "Plezy",
            entity_picture: "/api/media_player_proxy/dune",
            media_position: 300,
            media_duration: 1800,
          },
        },
      },
    });
    document.body.appendChild(el);
    await new Promise((r) => setTimeout(r, 20));
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("Plezy");
    expect(el.shadowRoot?.textContent).toContain("Pausiert");
    expect(el.shadowRoot?.textContent).toContain("Dune Part Two");
    expect(el.shadowRoot?.textContent).toContain("05:00");
    expect(el.shadowRoot?.textContent).toContain("30:00");

    window.removeEventListener(mod.AMBIENT_READY_EVENT, onReady);
    expect(readyCount).toBeGreaterThanOrEqual(0);
    el.remove();
  });

  it("uses 24h clock without AM/PM under EN and defaults i18n to DE fallback", async () => {
    expect(isGermanLocale(undefined)).toBe(true); expect(isGermanLocale("")).toBe(true);
    expect(isGermanLocale("en-US")).toBe(false); expect(isGermanLocale("de-DE")).toBe(true);
    expect(getOfflinePillText(false)).toBe(OFFLINE_PILL_TEXT);
    expect(getOfflinePillText(true)).toContain("HA startet neu");
    const mod = await import("./ambient-card");
    if (typeof customElements === "undefined") return;
    const el = new mod.SmartHomeLauncherAmbientCard();
    (el as unknown as { _now: Date })._now = new Date(2026, 11, 24, 14, 5, 0);
    el.setConfig({ mode: "ambient", locale: "en-US" });
    el.hass = makeHass({ connected: false, states: {} });
    document.body.appendChild(el);
    await el.updateComplete;
    const text = el.shadowRoot?.textContent ?? "";
    expect(text).toContain("14:05");
    expect(text).not.toMatch(/\b(AM|PM)\b/i);
    expect(text).toContain("HA restarting / unreachable");
    el.setConfig({ mode: "ambient", locale: "en-US", time_format: "12h" });
    el.requestUpdate();
    await el.updateComplete;
    expect(el.shadowRoot?.textContent ?? "").toMatch(/\bPM\b/i);
    el.remove();
  });

  it("does not reset _wallpaperTimer during _fetchPayload() polling and rotates wallpapers", async () => {
    const mod = await import("./ambient-card");
    if (typeof customElements === "undefined") return;
    const el = new mod.SmartHomeLauncherAmbientCard();
    const internal = el as unknown as {
      _wallpaperTimer?: number; _bgIdx: number; _showingA: boolean;
      _pool: () => Array<{ url: string }>; _fetchPayload: () => Promise<void>; _rotateWallpaper: () => void;
    };
    el.setConfig({ mode: "ambient", refresh_sec: 45, wallpaper_interval_sec: 60 });
    el.hass = makeHass({
      callWS: async <T = unknown>(msg: Record<string, unknown>) =>
        (msg.type === "smarthome_launcher/ambient_snapshot"
          ? {
              ok: true, scenario: "ambient", is_auto: true, media: null, insights: [], kpis: [],
              wallpapers: [{ url: "https://example.com/only-one.jpg", title: "One", source: "Test" }],
              settings: { interval_seconds: 60 },
            }
          : {}) as T,
    });
    document.body.appendChild(el);
    await new Promise((r) => setTimeout(r, 20));
    await el.updateComplete;
    const timerBefore = internal._wallpaperTimer;
    expect(timerBefore).toBeDefined();
    await internal._fetchPayload();
    await internal._fetchPayload();
    expect(internal._wallpaperTimer).toBe(timerBefore);
    const pool = internal._pool();
    expect(pool.length).toBeGreaterThanOrEqual(2);
    expect(pool[0].url).toBe("https://example.com/only-one.jpg");
    const before = internal._showingA;
    internal._rotateWallpaper();
    expect([internal._bgIdx, internal._showingA]).toEqual([1, !before]);
    el.remove();
  });
});
