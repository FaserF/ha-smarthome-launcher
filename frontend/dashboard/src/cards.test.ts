import { describe, expect, it } from "vitest";
import type { HassLike } from "../../types";
import { getActiveLights, getActiveMedia, resolveActiveScenario } from "./ambient-scenarios";
import {
  OFFLINE_EVENT_NAME,
  OFFLINE_PILL_TEXT,
  buildAmbientSnapshot,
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
  it("resolves auto scenarios by warning, media, and hour", () => {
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
    expect(resolveActiveScenario({ manual: "energy", hasMedia: true, hasWarning: false, hour: 2 })).toEqual({
      scenario: "energy",
      isAuto: false,
    });
  });

  it("excludes configured lights and returns active media", () => {
    const hass = makeHass({
      states: {
        "light.desk": { entity_id: "light.desk", state: "on", attributes: { friendly_name: "Desk" } },
        "light.skip": { entity_id: "light.skip", state: "on", attributes: { friendly_name: "Skip" } },
        "media_player.living": {
          entity_id: "media_player.living",
          state: "playing",
          attributes: { media_title: "Movie", media_artist: "Studio" },
        },
      },
    });
    expect(getActiveLights(hass, ["light.skip"])).toEqual(["Desk"]);
    expect(getActiveMedia(hass, ["media_player.living"])?.title).toBe("Movie");
  });
});

describe("ambient-snapshot", () => {
  it("supports all tv_screensaver dashboard config keys and aliases", () => {
    const hass = makeHass({
      states: {
        "weather.home": { entity_id: "weather.home", state: "cloudy", attributes: { temperature: 11 } },
        "sensor.rain": { entity_id: "sensor.rain", state: "65", attributes: { unit_of_measurement: "%" } },
        "sensor.warn": { entity_id: "sensor.warn", state: "2", attributes: {} },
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
    expect(snap.rain).toEqual({ value: "65", unit: "%" });
    expect(snap.hasWarning).toBe(true);
    expect(snap.warning).toBe("2");
    expect(snap.commute).toEqual({ value: "07:42", unit: "", delayed: true, cancelled: false });
    expect(snap.energy).toEqual({ value: "840", unit: "W" });
    expect(snap.calendar?.title).toBe("Standup");
    expect(snap.lightsCount).toBe(1);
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
    expect(snap.energy).toEqual({ value: "1.4", unit: "kW" });
  });

  it("detects offline state and kiosk query param", () => {
    expect(isHaOffline(makeHass({ connected: true }), { __faserfHaOffline: false })).toBe(false);
    expect(isHaOffline(makeHass({ connected: false }), { __faserfHaOffline: false })).toBe(true);
    expect(isHaOffline(makeHass({ connected: true }), { __faserfHaOffline: true })).toBe(true);
    expect(isKioskLocation("?kiosk")).toBe(true);
    expect(isKioskLocation("?foo=bar&kiosk=1")).toBe(true);
    expect(isKioskLocation("?view=default")).toBe(false);
  });
});

describe("ambient-card element", () => {
  it("registers hermes-tv-ambient-card alias and freezes snapshot with offline pill", async () => {
    const mod = await import("./ambient-card");
    expect(mod.HermesTvAmbientCard).toBeDefined();
    expect(mod.SmartHomeLauncherAmbientCard).toBeDefined();
    expect(Object.getPrototypeOf(mod.HermesTvAmbientCard)).toBe(mod.SmartHomeLauncherAmbientCard);

    if (typeof customElements === "undefined") return;
    expect(customElements.get("smarthome-launcher-ambient-card")).toBe(
      mod.SmartHomeLauncherAmbientCard
    );
    expect(customElements.get("hermes-tv-ambient-card")).toBe(mod.HermesTvAmbientCard);

    const el = new mod.SmartHomeLauncherAmbientCard();
    el.setConfig({
      mode: "night-clock",
      weather_entity: "weather.home",
      power_entity: "sensor.power",
      wallpapers: ["/local/wp1.jpg", "/local/wp2.jpg"],
      wallpaper_interval_sec: 60,
      dim_level: 0.2,
      refresh_sec: 30,
    });
    el.hass = makeHass({
      states: {
        "weather.home": { entity_id: "weather.home", state: "clear", attributes: { temperature: 9 } },
        "sensor.power": { entity_id: "sensor.power", state: "512", attributes: { unit_of_measurement: "W" } },
      },
    });
    document.body.appendChild(el);
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("512 W");
    expect(el.shadowRoot?.textContent).toContain("9°");
    expect(el.shadowRoot?.textContent).not.toContain(OFFLINE_PILL_TEXT);

    // Simulate HA disconnect and empty states — frozen snapshot must remain + offline pill shown.
    el.hass = makeHass({ connected: false, states: {} });
    window.dispatchEvent(new CustomEvent(OFFLINE_EVENT_NAME, { detail: { offline: true } }));
    await el.updateComplete;

    expect(el.shadowRoot?.textContent).toContain("512 W");
    expect(el.shadowRoot?.textContent).toContain("9°");
    expect(el.shadowRoot?.textContent).toContain(OFFLINE_PILL_TEXT);

    el.remove();
  });
});
