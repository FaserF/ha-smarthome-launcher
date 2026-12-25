export type SpatialDepthMode = "off" | "subtle" | "cinema";

export const SPATIAL_DEPTH_EVENT_NAME = "faserf-spatial-depth-change";
export const SPATIAL_DIM_FLAT_THRESHOLD = 0.55;
export const SPATIAL_DIM_RAMP_START = 0.85;

export interface SpatialBridgeDetail {
  mode?: string;
  dimFactor?: number;
  nightFlat?: boolean;
}

export interface EffectiveSpatialState {
  mode: SpatialDepthMode;
  intensity: number;
}

export function normalizeSpatialMode(raw: unknown): SpatialDepthMode {
  const s = typeof raw === "string" ? raw.trim().toLowerCase() : "";
  if (s === "off" || s === "none" || s === "false" || s === "0") return "off";
  if (s === "cinema" || s === "cinematic" || s === "high" || s === "strong") return "cinema";
  return "subtle";
}

/**
 * Resolves effective 3D stage mode and amplitude `[0..1]`, matching Kotlin's
 * `FaserfSpatialTokens.resolveEffectiveIntensity` 1:1.
 * Completely flattens on `off`, `night-clock`, strong auto-dim (`dimFactor <= 0.55`
 * or `dimOpacity >= 0.45`), or explicit nightFlat bridge signal.
 */
export function resolveEffectiveSpatialState(opts: {
  configuredMode?: unknown;
  bridge?: SpatialBridgeDetail;
  scenario: string;
  dimOpacity: number;
  reducedMotion?: boolean;
}): EffectiveSpatialState {
  const rawMode = opts.bridge?.mode ?? opts.configuredMode;
  const mode = normalizeSpatialMode(rawMode);
  if (mode === "off" || opts.reducedMotion || opts.scenario === "night-clock" || opts.bridge?.nightFlat) {
    return { mode: "off", intensity: 0 };
  }
  const opacityFactor = Math.max(0, Math.min(1, 1 - Math.max(0, Math.min(1, opts.dimOpacity))));
  const bridgeFactor =
    typeof opts.bridge?.dimFactor === "number" && Number.isFinite(opts.bridge.dimFactor)
      ? Math.max(0, Math.min(1, opts.bridge.dimFactor))
      : 1;
  const effectiveDimFactor = Math.min(opacityFactor, bridgeFactor);
  if (effectiveDimFactor <= SPATIAL_DIM_FLAT_THRESHOLD) {
    return { mode: "off", intensity: 0 };
  }
  const intensity =
    effectiveDimFactor >= SPATIAL_DIM_RAMP_START
      ? 1
      : (effectiveDimFactor - SPATIAL_DIM_FLAT_THRESHOLD) / (SPATIAL_DIM_RAMP_START - SPATIAL_DIM_FLAT_THRESHOLD);
  return { mode, intensity: Number(intensity.toFixed(3)) };
}
