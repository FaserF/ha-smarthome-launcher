/**
 * Maps screensaver icons to GPU-composited CSS animation classes.
 * Returns empty string whenever live wallpaper mode is inactive (static, timed out, or reduced motion).
 */
export function weatherLiveIconClass(condition: string | undefined, liveActive: boolean): string {
  if (!liveActive) return "";
  const c = (condition ?? "").trim().toLowerCase();
  if (c === "sunny" || c === "clear") return "live-icon icon-live-spin";
  if (c === "rainy" || c === "pouring" || c === "snowy-rainy") return "live-icon icon-live-rain";
  if (c === "snowy" || c === "hail") return "live-icon icon-live-snow";
  if (c === "lightning" || c === "lightning-rainy") return "live-icon icon-live-storm";
  if (c === "windy" || c === "windy-variant") return "live-icon icon-live-wind";
  if (c === "cloudy" || c === "partlycloudy" || c === "fog") return "live-icon icon-live-drift";
  return "live-icon icon-live-breathe";
}

export function livePulseClass(kind: "energy" | "light" | "media" | "warn", liveActive: boolean): string {
  if (!liveActive) return "";
  switch (kind) {
    case "energy":
      return "live-icon icon-live-spark";
    case "light":
      return "live-icon icon-live-breathe";
    case "media":
      return "live-icon icon-live-beat";
    case "warn":
      return "live-icon icon-live-warn";
  }
}
