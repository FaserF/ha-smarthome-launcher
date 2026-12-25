import { describe, expect, it } from "vitest";
import { normalizeSpatialMode, resolveEffectiveSpatialState } from "./ambient-spatial";

describe("ambient-spatial", () => {
  it("normalizes mode aliases and defaults to subtle", () => {
    expect(normalizeSpatialMode("off")).toBe("off");
    expect(normalizeSpatialMode("NONE")).toBe("off");
    expect(normalizeSpatialMode("cinema")).toBe("cinema");
    expect(normalizeSpatialMode("cinematic")).toBe("cinema");
    expect(normalizeSpatialMode(undefined)).toBe("subtle");
    expect(normalizeSpatialMode("unknown")).toBe("subtle");
  });

  it("flattens on off, night-clock, reducedMotion, bridge nightFlat, and deep dim", () => {
    expect(resolveEffectiveSpatialState({ configuredMode: "off", scenario: "ambient", dimOpacity: 0.1 })).toEqual({
      mode: "off",
      intensity: 0,
    });
    expect(resolveEffectiveSpatialState({ configuredMode: "cinema", scenario: "night-clock", dimOpacity: 0.1 })).toEqual({
      mode: "off",
      intensity: 0,
    });
    expect(
      resolveEffectiveSpatialState({ configuredMode: "subtle", scenario: "ambient", dimOpacity: 0.1, reducedMotion: true }),
    ).toEqual({ mode: "off", intensity: 0 });
    expect(
      resolveEffectiveSpatialState({
        configuredMode: "cinema",
        bridge: { mode: "cinema", nightFlat: true },
        scenario: "ambient",
        dimOpacity: 0.1,
      }),
    ).toEqual({ mode: "off", intensity: 0 });
    expect(resolveEffectiveSpatialState({ configuredMode: "cinema", scenario: "ambient", dimOpacity: 0.45 })).toEqual({
      mode: "off",
      intensity: 0,
    });
  });

  it("ramps intensity smoothly between dimFactor 0.85 and 0.55 and honors bridge overrides", () => {
    expect(resolveEffectiveSpatialState({ configuredMode: "subtle", scenario: "ambient", dimOpacity: 0.1 })).toEqual({
      mode: "subtle",
      intensity: 1,
    });
    const mid = resolveEffectiveSpatialState({
      configuredMode: "subtle",
      bridge: { mode: "cinema", dimFactor: 0.7 },
      scenario: "media",
      dimOpacity: 0.1,
    });
    expect(mid.mode).toBe("cinema");
    expect(mid.intensity).toBeCloseTo(0.5, 2);
  });
});
