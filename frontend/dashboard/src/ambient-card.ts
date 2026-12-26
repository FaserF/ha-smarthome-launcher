import { LitElement, type PropertyValues } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type {
  AmbientScreensaverPayload,
  AmbientServerSnapshot,
  AmbientSettings,
  AmbientWallpaper,
  HassLike,
} from "../../types";
import { acquireHaChromeHiding, isEditMode, isInPanelView } from "./ambient-chrome";
import {
  DEFAULT_LIVE_TIMEOUT_MINUTES,
  computeIdleDimOpacity,
  isLiveVideoAllowed,
  isVideoWallpaper,
  staticOnlyPool,
} from "./ambient-live";
import { renderAmbientView } from "./ambient-render";
import { SCENARIO_CYCLE, type TvScenario } from "./ambient-scenarios";
import {
  type AmbientCardConfig, type AmbientSnapshot, FALLBACK_WALLPAPERS, OFFLINE_EVENT_NAME,
  buildAmbientSnapshot, buildInsightCards, buildKpis, isGermanLocale, isHaOffline, isKioskLocation, mergeWallpaperPool,
} from "./ambient-snapshot";
import { SPATIAL_DEPTH_EVENT_NAME, type SpatialBridgeDetail, resolveEffectiveSpatialState } from "./ambient-spatial";
import { ambientSpatialStyles } from "./ambient-spatial-styles";
import { ambientCardStyles } from "./ambient-styles";

export type { AmbientCardConfig, AmbientSnapshot } from "./ambient-snapshot";

declare global {
  interface Window { __faserfHaOffline?: boolean; __faserfAmbientReady?: boolean; __faserfSpatialDepth?: SpatialBridgeDetail; }
}

const CACHE_KEY = "smarthome_tv_ambient_v1";
export const AMBIENT_READY_EVENT = "faserf-ambient-ready";

interface CachedState {
  payload?: AmbientScreensaverPayload;
  settings?: Partial<AmbientSettings>;
  snapshot?: AmbientSnapshot;
  snapshotWallpapers?: AmbientWallpaper[];
  mediaEntities?: string[];
}

@customElement("smarthome-launcher-ambient-card")
export class SmartHomeLauncherAmbientCard extends LitElement {
  static styles = [ambientCardStyles, ambientSpatialStyles];

  @property({ attribute: false }) public hass?: HassLike;
  @property({ type: Boolean, reflect: true }) public panel = false;

  @state() private _cfg: AmbientCardConfig = {};
  @state() private _settings: Partial<AmbientSettings> = {};
  @state() private _payload?: AmbientScreensaverPayload;
  @state() private _now = new Date();
  @state() private _offline = false;
  @state() private _bgIdx = 0;
  @state() private _showingA = true;
  @state() private _urlA = FALLBACK_WALLPAPERS[0].url;
  @state() private _urlB = "";
  @state() private _deckIdx = 0;
  @state() private _shift = { x: 0, y: 0 };
  @state() private _manualScenario?: string;
  @state() private _integrationMediaEntities: string[] = [];
  @state() private _snapshotWallpapers: AmbientWallpaper[] = [];
  @state() private _serverSnapshot?: AmbientServerSnapshot;
  @state() private _spatialBridge?: SpatialBridgeDetail;
  @state() private _manualPauseUntilMs = 0;

  private _lastSnapshot?: AmbientSnapshot;
  private _timers: number[] = [];
  private _refreshTimer?: number;
  private _wallpaperTimer?: number;
  private _activeRefreshSec?: number;
  private _activeWpSec?: number;
  private _releaseChrome?: () => void;
  private _loadedOnce = false;
  private _legacyPayloadUnsupported = false;
  private _loadedWallpapers = new Set<string>();
  private _failedVideoUrls = new Set<string>();
  private _sessionStartedMs = Date.now();
  private _wallpaperReady = false;
  private _readyDispatched = false;

  private readonly _onOfflineChange = (ev: Event): void => {
    const detail = (ev as CustomEvent<{ offline?: boolean }>).detail;
    this._offline = detail?.offline ?? isHaOffline(this.hass, window);
  };
  private readonly _onSpatialChange = (ev: Event): void => {
    const detail = (ev as CustomEvent<SpatialBridgeDetail>).detail;
    this._spatialBridge = detail ?? window.__faserfSpatialDepth;
  };

  private readonly _onStepEvent = (ev: Event): void => {
    const dir = (ev as CustomEvent<{ dir?: number }>).detail?.dir ?? 1;
    this._stepSpotlight(dir);
  };
  private readonly _onKeyDown = (ev: KeyboardEvent): void => {
    if (ev.key === "ArrowRight") { ev.preventDefault(); this._stepSpotlight(1); }
    else if (ev.key === "ArrowLeft") { ev.preventDefault(); this._stepSpotlight(-1); }
    else if (ev.key === "Enter") {
      const stage = this._serverSnapshot?.spotlight_stage;
      const active = stage?.primary_card;
      if (active?.id && (active.kind === "notification" || active.kind === "camera_alert")) {
        ev.preventDefault();
        void this.hass?.callWS({ type: "smarthome_launcher/ambient_action", action: "dismiss", id: active.id });
      }
    }
  };
  private _stepSpotlight(dir: number): void {
    this._deckIdx = Math.max(0, this._deckIdx + dir);
    this._manualPauseUntilMs = Date.now() + 20_000;
  }

  private readonly _onCycle = (ev: Event): void => {
    const dir = (ev as CustomEvent<{ dir?: number }>).detail?.dir ?? 1;
    const cur =
      this._manualScenario && SCENARIO_CYCLE.includes(this._manualScenario as TvScenario)
        ? SCENARIO_CYCLE.indexOf(this._manualScenario as TvScenario)
        : -1;
    this._manualScenario = SCENARIO_CYCLE[(cur + dir + SCENARIO_CYCLE.length) % SCENARIO_CYCLE.length];
  };

  public setConfig(config: AmbientCardConfig): void {
    this._cfg = { ...(config ?? {}) };
    this._bgIdx = 0;
    const pool = this._pool();
    if (pool[0]?.url) {
      this._urlA = pool[0].url;
      this._showingA = true;
      this._ensureWallpaperLoaded(this._urlA);
    }
    this._resetDynamicTimers();
  }

  public getCardSize(): number {
    return this._isKiosk() ? 10 : 6;
  }

  public connectedCallback(): void {
    super.connectedCallback();
    this._offline = isHaOffline(this.hass, window);
    this._hydrateCache();
    this._syncKioskClass();

    if (this._shouldHideChrome()) {
      this._releaseChrome = acquireHaChromeHiding(document);
    }

    window.addEventListener(OFFLINE_EVENT_NAME, this._onOfflineChange);
    window.addEventListener(SPATIAL_DEPTH_EVENT_NAME, this._onSpatialChange);
    if (window.__faserfSpatialDepth) this._spatialBridge = window.__faserfSpatialDepth;
    window.addEventListener("smarthome-tv-cycle-scenario", this._onCycle);
    window.addEventListener("hermes-tv-cycle-scenario", this._onCycle);
    window.addEventListener("faserf-ambient-step", this._onStepEvent);
    window.addEventListener("keydown", this._onKeyDown);

    this._timers.push(
      window.setInterval(() => {
        this._now = new Date();
      }, 1000),
      window.setInterval(() => {
        if (Date.now() < this._manualPauseUntilMs) return;
        this._deckIdx += 1;
      }, 18000),
      window.setInterval(() => {
        if (this._payload?.settings?.oled_shift ?? true) {
          this._shift = {
            x: Math.round((Math.random() - 0.5) * 10),
            y: Math.round((Math.random() - 0.5) * 6),
          };
        }
      }, 60000)
    );

    this._resetDynamicTimers();
    this._ensureWallpaperLoaded(this._urlA);
    if (this.hass && !this._loadedOnce) {
      void this._fetchPayload();
    }
  }

  public disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener(OFFLINE_EVENT_NAME, this._onOfflineChange);
    window.removeEventListener(SPATIAL_DEPTH_EVENT_NAME, this._onSpatialChange);
    window.removeEventListener("smarthome-tv-cycle-scenario", this._onCycle);
    window.removeEventListener("hermes-tv-cycle-scenario", this._onCycle);
    window.removeEventListener("faserf-ambient-step", this._onStepEvent);
    window.removeEventListener("keydown", this._onKeyDown);
    this._timers.forEach((id) => window.clearInterval(id));
    this._timers = [];
    this._clearDynamicTimers();
    this._releaseChrome?.();
    this._releaseChrome = undefined;
  }

  protected updated(changed: PropertyValues<this>): void {
    super.updated(changed);
    this._syncKioskClass();
    if (changed.has("hass") && this.hass && !this._loadedOnce && !this._isOffline()) {
      void this._fetchPayload();
    }
    if (changed.has("panel")) {
      if (this._shouldHideChrome() && !this._releaseChrome) {
        this._releaseChrome = acquireHaChromeHiding(document);
      } else if (!this._shouldHideChrome() && this._releaseChrome) {
        this._releaseChrome();
        this._releaseChrome = undefined;
      }
    }
    const activeBg = this._showingA ? this._urlA : this._urlB;
    if (activeBg) this._ensureWallpaperLoaded(activeBg);
    this._maybeMarkReady();
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    super.willUpdate(changed);
    const hassRef = !this._isOffline() && this.hass ? this.hass : undefined;
    if (hassRef || !this._lastSnapshot) {
      this._lastSnapshot = buildAmbientSnapshot(
        this._cfg,
        hassRef,
        this._now,
        this._manualScenario,
        this._integrationMediaEntities
      );
      if (hassRef) this._persistCache();
    }
  }

  private _isKiosk(): boolean {
    const search = typeof window !== "undefined" ? window.location?.search ?? "" : "";
    return this.panel || isKioskLocation(search) || isInPanelView(this);
  }

  private _shouldHideChrome(): boolean {
    const search = typeof window !== "undefined" ? window.location?.search ?? "" : "";
    return !isEditMode(search) && this._isKiosk();
  }

  private _syncKioskClass(): void {
    const kiosk = this._isKiosk() && !isEditMode(window.location?.search ?? "");
    this.classList.toggle("kiosk", kiosk);
  }

  private _isOffline(): boolean {
    return this._offline || isHaOffline(this.hass, window);
  }

  private _dimOpacity(): number {
    if (this._cfg.dim_level !== undefined) {
      const raw = Number(this._cfg.dim_level);
      if (!Number.isNaN(raw)) return Math.min(0.95, Math.max(0, raw > 1 ? raw / 100 : raw));
    }
    if (this._settings.dim_level !== undefined) {
      return Math.min(0.95, Math.max(0, Number(this._settings.dim_level) || 0));
    }
    if (this._payload?.settings?.dim_percent !== undefined) {
      return Math.min(0.65, Math.max(0.08, this._payload.settings.dim_percent / 100)) * 0.42;
    }
    return 0.14;
  }

  private _pool(): AmbientWallpaper[] {
    const merged = mergeWallpaperPool(this._cfg.wallpapers, this._settings.custom_url, this._snapshotWallpapers, this._payload?.wallpapers);
    return this._isLiveTimedOut() || this._settings.wallpaper_type !== "live" ? staticOnlyPool(merged) : merged;
  }

  private _isLiveTimedOut(): boolean {
    const min = Number(this._settings.live_wallpaper_timeout_minutes ?? DEFAULT_LIVE_TIMEOUT_MINUTES);
    return min > 0 && (Date.now() - this._sessionStartedMs) >= min * 60_000;
  }

  private _clearDynamicTimers(): void {
    if (this._refreshTimer !== undefined) window.clearInterval(this._refreshTimer);
    if (this._wallpaperTimer !== undefined) window.clearInterval(this._wallpaperTimer);
    this._refreshTimer = this._wallpaperTimer = undefined;
    this._activeRefreshSec = this._activeWpSec = undefined;
  }

  private _resetDynamicTimers(): void {
    if (!this.isConnected) return this._clearDynamicTimers();
    const refreshSec = Math.max(10, Number(this._cfg.refresh_sec ?? 45) || 45);
    if (this._refreshTimer === undefined || refreshSec !== this._activeRefreshSec) {
      if (this._refreshTimer !== undefined) window.clearInterval(this._refreshTimer);
      this._activeRefreshSec = refreshSec;
      this._refreshTimer = window.setInterval(() => !this._isOffline() && void this._fetchPayload(), refreshSec * 1000);
    }
    const wpSec = Math.max(
      10,
      Number(this._cfg.wallpaper_interval_sec ?? this._settings.interval_seconds ?? this._payload?.settings?.interval_seconds ?? 60) || 60
    );
    if (this._wallpaperTimer === undefined || wpSec !== this._activeWpSec) {
      if (this._wallpaperTimer !== undefined) window.clearInterval(this._wallpaperTimer);
      this._activeWpSec = wpSec;
      this._wallpaperTimer = window.setInterval(() => this._rotateWallpaper(), wpSec * 1000);
    }
  }

  private _preload(url: string): void { if (!url || typeof Image === "undefined") return; const img = new Image(); img.onload = () => { this._loadedWallpapers.add(url); }; img.src = url; }
  private _ensureWallpaperLoaded(url: string): void {
    if (!url) return;
    if (this._loadedWallpapers.has(url) || typeof Image === "undefined") { this._wallpaperReady = true; this._maybeMarkReady(); return; }
    const img = new Image();
    const finish = () => { this._loadedWallpapers.add(url); this._wallpaperReady = true; this._maybeMarkReady(); };
    img.onload = finish; img.onerror = finish; img.src = url; if (img.complete) finish();
  }

  private _maybeMarkReady(): void {
    if (this._readyDispatched || !this._wallpaperReady || !this._lastSnapshot) return;
    this._readyDispatched = true;
    if (typeof window !== "undefined") {
      window.__faserfAmbientReady = true;
      window.dispatchEvent(new CustomEvent(AMBIENT_READY_EVENT, { detail: { scenario: this._lastSnapshot.scenario, hasMedia: Boolean(this._lastSnapshot.media) } }));
    }
  }

  private _rotateWallpaper(): void {
    const pool = this._pool();
    if (pool.length <= 1) return;
    this._bgIdx = (this._bgIdx + 1) % pool.length;
    const nextUrl = pool[this._bgIdx].url;
    this._preload(pool[(this._bgIdx + 1) % pool.length].url);
    if (this._showingA) this._urlB = nextUrl;
    else this._urlA = nextUrl;
    this._showingA = !this._showingA;
  }

  private _hydrateCache(): void {
    try {
      const raw = window.localStorage.getItem(CACHE_KEY);
      if (!raw) return;
      const p = JSON.parse(raw) as CachedState;
      if (p.settings) this._settings = p.settings;
      if (p.payload?.ok) { this._payload = p.payload; if (p.payload.wallpapers?.[0]?.url) this._urlA = p.payload.wallpapers[0].url; if (p.payload.wallpapers?.[1]?.url) this._preload(p.payload.wallpapers[1].url); }
      if (p.snapshot && !this._lastSnapshot) this._lastSnapshot = p.snapshot;
      if (p.snapshotWallpapers?.length) this._snapshotWallpapers = p.snapshotWallpapers;
      if (Array.isArray(p.mediaEntities)) this._integrationMediaEntities = p.mediaEntities;
    } catch { /* ignore storage errors */ }
  }

  private _persistCache(): void {
    try {
      window.localStorage.setItem(CACHE_KEY, JSON.stringify({ payload: this._payload, settings: this._settings, snapshot: this._lastSnapshot, snapshotWallpapers: this._snapshotWallpapers, mediaEntities: this._integrationMediaEntities }));
    } catch { /* ignore quota errors */ }
  }

  private async _fetchPayload(): Promise<void> {
    if (!this.hass || this._isOffline()) return;
    this._loadedOnce = true;

    let gotSnapshot = false;
    try {
      const snapRes = await this.hass.callWS<AmbientServerSnapshot>({
        type: "smarthome_launcher/ambient_snapshot",
      });
      if (snapRes?.ok) {
        gotSnapshot = true;
        this._serverSnapshot = snapRes;
        if (snapRes.settings) {
          this._settings = snapRes.settings;
          this._integrationMediaEntities = [
            ...(snapRes.settings.primary_media_player ? [snapRes.settings.primary_media_player] : []),
            ...(snapRes.settings.linked_media_players ?? []),
          ];
          this._resetDynamicTimers();
        }
        if (snapRes.wallpapers?.length) {
          this._snapshotWallpapers = snapRes.wallpapers;
          if (!this._urlA || this._urlA === FALLBACK_WALLPAPERS[0].url) {
            this._urlA = snapRes.wallpapers[0].url;
            this._ensureWallpaperLoaded(this._urlA);
          }
        }
      }
    } catch {
      // Fall back to ambient_config if ambient_snapshot is unavailable.
    }

    if (!gotSnapshot) {
      try {
        const res = await this.hass.callWS<{ ok?: boolean; settings?: AmbientSettings }>({
          type: "smarthome_launcher/ambient_config",
        });
        if (res?.settings) {
          this._settings = res.settings;
          this._resetDynamicTimers();
        }
      } catch {
        // Optional settings command; fall back to card config.
      }
    }

    if (!this._legacyPayloadUnsupported) {
      try {
        const legacy = await this.hass.callWS<AmbientScreensaverPayload>({
          type: "hermes_agent/tv_screensaver",
        });
        if (legacy?.ok) {
          this._payload = legacy;
          const first = legacy.wallpapers?.[0]?.url;
          if (first && (!this._urlA || this._urlA === FALLBACK_WALLPAPERS[0].url)) {
            this._urlA = first;
          }
          if (legacy.wallpapers?.[1]?.url) this._preload(legacy.wallpapers[1].url);
        }
      } catch (err) {
        if ((err as { code?: string })?.code === "unknown_command") {
          this._legacyPayloadUnsupported = true;
        }
      }
    }

    this._persistCache();
  }

  protected render() {
    const forcedLocale = this._cfg.force_locale || this._settings.force_locale;
    const locale =
      forcedLocale === "de" || forcedLocale === "en"
        ? forcedLocale
        : this._cfg.locale ||
          this.hass?.language ||
          (typeof navigator !== "undefined" ? navigator.language : "") ||
          "en";
    const isDe = isGermanLocale(locale);
    const use12h = (this._cfg.time_format ?? this._settings.time_format) === "12h";
    const snap =
      this._lastSnapshot ??
      buildAmbientSnapshot(this._cfg, this.hass, this._now, this._manualScenario, this._integrationMediaEntities);
    const showSeconds =
      this._cfg.show_seconds ?? this._settings.show_seconds ?? this._payload?.settings?.show_seconds ?? false;
    const showWeather = this._settings.show_weather ?? this._payload?.settings?.show_weather ?? true;
    const showSmarthome = this._settings.show_energy ?? this._payload?.settings?.show_smarthome ?? true;
    const showMedia = this._settings.show_media ?? this._payload?.settings?.show_media ?? true;
    const wallpaperMotion = this._cfg.wallpaper_motion ?? this._settings.wallpaper_motion ?? true;

    const pool = this._pool();
    const activeWp = pool[this._bgIdx % pool.length];
    const elapsedMin = (Date.now() - this._sessionStartedMs) / 60_000;
    const docHidden = typeof document !== "undefined" && document.hidden;
    const liveOk = isLiveVideoAllowed(activeWp, this._settings.wallpaper_type === "live", this._isLiveTimedOut(), this._failedVideoUrls, docHidden);
    const reducedMotion = typeof window !== "undefined" && Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
    const kb = wallpaperMotion && !liveOk && !reducedMotion && snap.scenario !== "night-clock";
    const mediaBgUrl = snap.media?.backdrop || snap.media?.picture;
    const useMediaBg = snap.scenario === "media" && Boolean(mediaBgUrl);
    const stage = this._serverSnapshot?.spotlight_stage;
    const rawInsights = stage?.items?.length
      ? stage.items
      : buildInsightCards(snap, this._payload, isDe, this._cfg.commute_label);
    const insights = rawInsights.filter((c) => {
      const cat = (c.category ?? "").toUpperCase();
      return !cat.includes("COMMUTE") && !cat.includes("PENDEL") && !cat.includes("TRANSIT");
    });
    const hasPinned = Boolean(stage?.has_pinned_alert);
    const pinnedCard = hasPinned ? (stage?.primary_card ?? insights[0]) : undefined;
    const rotatingPool = pinnedCard ? insights.filter((c) => c.id !== pinnedCard.id && c.title !== pinnedCard.title) : insights;
    const rotIdx = rotatingPool.length > 0 ? this._deckIdx % rotatingPool.length : 0;
    const cards = pinnedCard
      ? (rotatingPool.length > 0 ? [pinnedCard, rotatingPool[rotIdx]] : [pinnedCard])
      : (rotatingPool.length > 0 ? [rotatingPool[rotIdx]] : []);
    const { pinned, secondary } = buildKpis(snap, this._payload, { showSmarthome, showMedia, isDe });
    const stagePills = stage?.status_pills?.length ? stage.status_pills : [...pinned, ...secondary].slice(0, 3);

    const dimOpacity = computeIdleDimOpacity(this._dimOpacity(), elapsedMin, snap.scenario === "night-clock");
    const spatial = resolveEffectiveSpatialState({
      configuredMode: this._cfg.spatial_depth_mode ?? this._settings.spatial_depth_mode ?? this._payload?.settings?.spatial_depth_mode,
      bridge: this._spatialBridge,
      scenario: snap.scenario,
      dimOpacity,
      reducedMotion,
    });

    return renderAmbientView({
      snap, isDe, offline: this._isOffline(),
      hhmm: this._now.toLocaleTimeString(locale, use12h ? { hour: "2-digit", minute: "2-digit", hour12: true } : { hour: "2-digit", minute: "2-digit", hour12: false, hourCycle: "h23" }),
      sec: `:${String(this._now.getSeconds()).padStart(2, "0")}`,
      showSeconds,
      dateStr: this._now.toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" }),
      showWeather, showMedia,
      bgA: useMediaBg ? mediaBgUrl! : (isVideoWallpaper(activeWp) ? (activeWp.poster_url || FALLBACK_WALLPAPERS[0].url) : this._urlA),
      bgB: useMediaBg ? mediaBgUrl! : this._urlB,
      showingA: this._showingA,
      liveVideoUrl: liveOk ? activeWp?.url : undefined,
      livePosterUrl: liveOk ? (activeWp?.poster_url || FALLBACK_WALLPAPERS[0].url) : undefined,
      onVideoError: () => { if (activeWp?.url) { this._failedVideoUrls.add(activeWp.url); this._rotateWallpaper(); } },
      kb, useMediaBg, dimOpacity, shift: this._shift, payload: this._payload, cards, hasPinnedAlert: hasPinned,
      rotationCount: rotatingPool.length, rotationIndex: rotIdx, pinned: stagePills.slice(0, 3), secSlice: [],
      creditText: [activeWp?.reason, activeWp?.title, activeWp?.source].filter(Boolean).join(" • "),
      hourly: (this._payload?.hourly_forecast ?? []).slice(0, snap.scenario === "morning" ? 5 : 4),
      spatialMode: spatial.mode, spatialIntensity: spatial.intensity,
    });
  }
}

export class HermesTvAmbientCard extends SmartHomeLauncherAmbientCard {}

if (typeof customElements !== "undefined" && !customElements.get("hermes-tv-ambient-card")) {
  customElements.define("hermes-tv-ambient-card", HermesTvAmbientCard);
}
