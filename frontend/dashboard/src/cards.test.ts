import { describe, expect, it } from "vitest";
import type { HassLike } from "../../types";
import { getActiveLights, getActiveMedia, resolveActiveScenario } from "./ambient-scenarios";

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
    const hass: HassLike = {
      states: {
        "light.desk": { entity_id: "light.desk", state: "on", attributes: { friendly_name: "Desk" } },
        "light.skip": { entity_id: "light.skip", state: "on", attributes: { friendly_name: "Skip" } },
        "media_player.living": {
          entity_id: "media_player.living",
          state: "playing",
          attributes: { media_title: "Movie", media_artist: "Studio" },
        },
      },
      callWS: async <T = unknown>() => ({}) as T,
      callService: async () => ({}),
    };
    expect(getActiveLights(hass, ["light.skip"])).toEqual(["Desk"]);
    expect(getActiveMedia(hass, ["media_player.living"])?.title).toBe("Movie");
  });
});
