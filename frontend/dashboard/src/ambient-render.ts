import { html, nothing } from "lit";
import type { AmbientInsightCard, AmbientScreensaverPayload } from "../../types";
import { livePulseClass, weatherLiveIconClass } from "./ambient-live-icons";
import { type MediaInfo, buildQrDataUrl, formatMediaTime, getScenarioLabel } from "./ambient-scenarios";
import { type AmbientSnapshot, getOfflinePillText } from "./ambient-snapshot";

export interface AmbientRenderContext {
  snap: AmbientSnapshot;
  isDe: boolean;
  offline: boolean;
  hhmm: string;
  sec: string;
  showSeconds: boolean;
  dateStr: string;
  showWeather: boolean;
  showMedia: boolean;
  bgA: string;
  bgB: string;
  showingA: boolean;
  liveVideoUrl?: string;
  livePosterUrl?: string;
  onVideoError?: () => void;
  kb: boolean;
  useMediaBg: boolean;
  dimOpacity: number;
  shift: { x: number; y: number };
  payload?: AmbientScreensaverPayload;
  cards: AmbientInsightCard[];
  hasPinnedAlert?: boolean;
  rotationCount?: number;
  rotationIndex?: number;
  pinned: string[];
  secSlice: string[];
  creditText: string;
  hourly: Array<{ time: string; icon: string; temp: string }>;
  spatialMode?: "off" | "subtle" | "cinema";
  spatialIntensity?: number;
}

export function renderMediaHero(media: MediaInfo, isDe = false, liveIcons = false) {
  const isPaused = media.state === "paused";
  const statusLabel = isPaused
    ? isDe ? "Pausiert" : "Paused"
    : isDe ? "Wiedergabe" : "Playing";
  const showProgress = media.durationSec > 0 || media.progressPct > 0;
  const mediaCls = livePulseClass("media", liveIcons && !isPaused);
  return html`
    <div class="media-hero ${isPaused ? "is-paused" : "is-playing"}">
      ${media.picture
        ? html`<img class="media-art" src=${media.picture} alt=${media.title} />`
        : nothing}
      <div class="media-meta">
        <div class="media-badges">
          <span class="media-src"><span class=${mediaCls}>🎬</span> ${media.source}</span>
          <span class="media-status ${isPaused ? "paused" : "playing"}">
            <span class="status-dot"></span>${statusLabel}
          </span>
        </div>
        <div class="media-title">${media.title}</div>
        ${media.subtitle ? html`<div class="media-sub">${media.subtitle}</div>` : nothing}
        ${showProgress
          ? html`
              <div class="media-progress">
                <div class="progress-wrap">
                  <div class="progress-fill" style=${`width:${media.progressPct}%`}></div>
                </div>
                ${media.durationSec > 0
                  ? html`
                      <div class="progress-times">
                        <span>${formatMediaTime(media.positionSec)}</span>
                        <span>${formatMediaTime(media.durationSec)}</span>
                      </div>
                    `
                  : nothing}
              </div>
            `
          : nothing}
      </div>
    </div>
  `;
}

export function renderEnergyBody(snap: AmbientSnapshot, isDe: boolean, liveIcons = false) {
  const powerDisplay = snap.energy
    ? snap.energy.watts !== null && snap.energy.unit === "W"
      ? `${snap.energy.watts} W`
      : `${snap.energy.value} ${snap.energy.unit}`.trim()
    : "—";
  const lampWord = isDe
    ? snap.lightsCount === 1
      ? "aktive Lampe"
      : "aktive Lampen"
    : snap.lightsCount === 1
      ? "active light"
      : "active lights";

  return html`
    <div class="energy-grid">
      <div class="card" style="border-color:rgba(52,211,153,.45)">
        <div class="cat" style="color:var(--ambient-ok)"><span class=${livePulseClass("energy", liveIcons)}>⚡</span> ${isDe ? "ENERGIE LIVE" : "ENERGY LIVE"}</div>
        <div class="power-big">${powerDisplay}</div>
        <div class="csub">${snap.lightsCount} ${lampWord}</div>
      </div>
      <div class="card" style="border-color:rgba(251,191,36,.4)">
        <div class="cat" style="color:var(--ambient-warn)">
          <span class=${livePulseClass("light", liveIcons)}>💡</span> ${isDe ? "AKTIVE LICHTER & GERÄTE" : "ACTIVE LIGHTS & DEVICES"}
        </div>
        <div class="list-pills">
          ${snap.activeLights.length
            ? snap.activeLights.slice(0, 10).map((name) => html`<span class="chip">${name}</span>`)
            : html`<span class="csub">
                ${isDe ? "Alle Lichter sind ausgeschaltet." : "All lights are turned off."}
              </span>`}
        </div>
      </div>
    </div>
  `;
}

function renderInsightsGrid(ctx: AmbientRenderContext) {
  const { snap, showMedia, payload, cards } = ctx;
  const commutePill = payload?.commute_status || snap.commute?.formatted;
  const alertItem = snap.alerts?.[0];
  return html`
    ${alertItem
      ? html`
          <div class="mid">
            <div class="pill alert ${alertItem.severity === "critical" ? "critical" : ""}">
              ⚠️ ${alertItem.title}
            </div>
            ${commutePill ? html`<div class="pill">🚆 ${commutePill}</div>` : nothing}
            ${showMedia && snap.media ? html`<div class="pill media">🎵 ${snap.media.title}</div>` : nothing}
          </div>
        `
      : snap.scenario === "morning" && commutePill
        ? html`
            <div class="mid">
              <div class="pill">🚆 ${commutePill}</div>
              ${showMedia && snap.media ? html`<div class="pill media">🎵 ${snap.media.title}</div>` : nothing}
            </div>
          `
        : showMedia && snap.media
          ? html`<div class="mid"><div class="pill media">🎵 ${snap.media.title}</div></div>`
          : nothing}
    <div class="insights ${ctx.hasPinnedAlert && cards.length > 1 ? "split" : ""}">
      ${cards.map((c, idx) => {
        const qrSrc = buildQrDataUrl(c.qr_url);
        const isUrgent = c.triage_tier === "urgent" || c.triage_tier === "critical" || c.kind === "camera_alert";
        const pct = typeof c.live_card?.progress === "number" ? Math.max(0, Math.min(100, c.live_card.progress)) : null;
        return html`
          <div class="card ${isUrgent ? "urgent" : ""}" style=${`border-color:${c.accent_hex || "rgba(255,255,255,0.16)"}`}>
            <div class="card-row">
              ${c.image_url ? html`<img class="snap-thumb" src=${c.image_url} alt=${c.title} />` : nothing}
              <div class="card-body">
                <div class="cat" style=${`color:${c.accent_hex || "var(--ambient-accent)"}`}>
                  ${c.icon || "✨"} ${c.category}${c.live_card?.eta_text ? ` · ${c.live_card.eta_text}` : ""}
                </div>
                <div class="ctitle">${c.title}</div>
                <div class="csub">${c.subtitle}</div>
                ${idx === cards.length - 1 && (ctx.rotationCount ?? 0) > 1
                  ? html`<div class="rot-dots">${Array.from({ length: Math.min(7, ctx.rotationCount!) }, (_, d) => html`<span class="rot-dot ${d === ((ctx.rotationIndex ?? 0) % Math.min(7, ctx.rotationCount!)) ? "active" : ""}"></span>`)}</div>`
                  : nothing}
              </div>
              ${qrSrc
                ? html`<div class="qr-box">
                    <img class="qr-img" src=${qrSrc} alt="QR" />
                    <span class="qr-lbl">${c.qr_caption || "Scan"}</span>
                  </div>`
                : nothing}
            </div>
            ${pct !== null
              ? html`<div class="live-track"><div class="live-fill" style=${`width:${pct}%;background:${c.accent_hex || "var(--ambient-accent)"}`}></div></div>`
              : nothing}
          </div>
        `;
      })}
    </div>
  `;
}

export function renderAmbientView(ctx: AmbientRenderContext) {
  const { snap, isDe, offline, hhmm, sec, showSeconds, dateStr, showWeather, hourly, payload } = ctx;
  const modePrefix = snap.isAuto ? "AUTO" : isDe ? "MANUELL" : "MANUAL";
  const spatialMode = ctx.spatialMode ?? "subtle";
  const spatialStyle = spatialMode !== "off" ? `--spatial-intensity:${ctx.spatialIntensity ?? 1}` : "";

  return html`
    <div class="stage" data-spatial=${spatialMode} style=${spatialStyle}>
      <div
        class="bg ${ctx.showingA ? "show" : ""} ${ctx.kb ? "kb" : ""} ${ctx.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${ctx.bgA}')`}
      ></div>
      <div
        class="bg ${!ctx.showingA ? "show" : ""} ${ctx.kb ? "kb" : ""} ${ctx.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${ctx.bgB}')`}
      ></div>
      ${ctx.liveVideoUrl && !ctx.useMediaBg
        ? html`<video
            class="bg-video"
            src=${ctx.liveVideoUrl}
            poster=${ctx.livePosterUrl || ctx.bgA || ""}
            autoplay
            muted
            loop
            playsinline
            preload="auto"
            @error=${() => ctx.onVideoError?.()}
          ></video>`
        : nothing}
      <div class="vignette ${snap.scenario === "night-clock" ? "night" : ""}"></div>
      <div class="dim" style=${`opacity:${ctx.dimOpacity}`}></div>

      <div class="content" style=${`transform:translate(${ctx.shift.x}px, ${ctx.shift.y}px)`}>
        <div class="top">
          <div>
            <div class="badge-row">
              <span class="mode-badge">
                ${modePrefix} • ${getScenarioLabel(snap.scenario, isDe)}
              </span>
              ${offline
                ? html`<span class="offline-pill" role="status" aria-live="polite">
                    <span class="offline-dot"></span>${getOfflinePillText(isDe)}
                  </span>`
                : nothing}
            </div>
            ${snap.scenario !== "night-clock"
              ? html`
                  <div class="clock-wrap">
                    <span class="clock">${hhmm}</span>
                    ${showSeconds ? html`<span class="sec">${sec}</span>` : nothing}
                  </div>
                  <div class="date">${dateStr}</div>
                `
              : nothing}
          </div>

          ${showWeather && snap.weather
            ? html`
                <div class="weather">
                  <div class="w-main">
                    <span class=${weatherLiveIconClass(snap.weather.condition ?? snap.weather.state, Boolean(ctx.liveVideoUrl))}>${snap.weather.icon}</span>
                    ${snap.weather.temp !== undefined
                      ? `${snap.weather.temp}°C`
                      : payload?.weather_formatted || snap.weather.label || "—"}
                  </div>
                  <div class="w-sub">
                    ${[
                      snap.weather.label,
                      snap.weather.locationLabel,
                      snap.rain ? `💧 ${snap.rain.value}${snap.rain.unit}` : "",
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </div>
                  <div class="chips">
                    ${hourly.map((h) => html`<span class="chip">${h.time} ${h.icon} ${h.temp}</span>`)}
                    ${snap.hasWarning && snap.warning
                      ? html`<span class="chip warn"><span class=${livePulseClass("warn", Boolean(ctx.liveVideoUrl))}>⚠️</span> ${snap.warning}</span>`
                      : nothing}
                  </div>
                </div>
              `
            : nothing}
        </div>

        ${snap.scenario === "night-clock"
          ? html`
              <div class="night-center">
                <div class="clock hero">${hhmm}</div>
                <div class="date">${dateStr}</div>
              </div>
            `
          : snap.scenario === "media" && snap.media
            ? renderMediaHero(snap.media, isDe, Boolean(ctx.liveVideoUrl))
            : snap.scenario === "energy"
              ? renderEnergyBody(snap, isDe, Boolean(ctx.liveVideoUrl))
              : renderInsightsGrid(ctx)}

        <div class="bottom">
          <div class="kpi-groups">
            <div class="kpis">${ctx.pinned.map((k) => html`<span class="kpi pinned">${k}</span>`)}</div>
            ${ctx.secSlice.length && snap.scenario !== "night-clock"
              ? html`<div class="kpis">${ctx.secSlice.map((k) => html`<span class="kpi">${k}</span>`)}</div>`
              : nothing}
          </div>
          <div class="credit">${ctx.creditText}</div>
        </div>
      </div>
    </div>
  `;
}
