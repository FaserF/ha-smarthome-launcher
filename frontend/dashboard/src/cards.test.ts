import { describe, expect, it } from "vitest";
import type { HassLike } from "../../types";
import { KIOSK_STYLE_ID, hideHaChrome, isEditMode, restoreHaChrome } from "./ambient-chrome";
import {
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
    expect(media?.picture).toBe("/api/media_proxy/1");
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
    expect(insights.some((i) => i.category.includes("S-Bahn"))).toBe(true);

    const kpis = buildKpis(snap, { ok: true, kpis: ["🤖 2 Agenten", "⚡ dup"] }, {
      showSmarthome: true,
      showMedia: true,
      isDe: true,
    });
    expect(kpis.pinned).toContain("⚡ 840 W");
    expect(kpis.pinned).toContain("💡 1 Licht");
    expect(kpis.secondary).toEqual(["🤖 2 Agenten"]);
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
    expect(el.shadowRoot?.textContent).not.toContain(OFFLINE_PILL_TEXT);

    el.hass = makeHass({ connected: false, states: {} });
    window.dispatchEvent(new CustomEvent(OFFLINE_EVENT_NAME, { detail: { offline: true } }));
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("512 W");
    expect(el.shadowRoot?.textContent).toContain("9°C");
    expect(el.shadowRoot?.textContent).toContain(OFFLINE_PILL_TEXT);

    el.remove();
  });
});
