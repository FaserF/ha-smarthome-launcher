import { LitElement, type PropertyValues, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { AmbientSettings, HassLike } from "../../types";
import { SCENARIO_LABELS } from "./ambient-scenarios";
import {
  type AmbientCardConfig,
  type AmbientSnapshot,
  OFFLINE_EVENT_NAME,
  OFFLINE_PILL_TEXT,
  buildAmbientSnapshot,
  isHaOffline,
  isKioskLocation,
} from "./ambient-snapshot";
import { ambientCardStyles } from "./ambient-styles";

export type { AmbientCardConfig, AmbientSnapshot } from "./ambient-snapshot";

declare global {
  interface Window {
    __faserfHaOffline?: boolean;
  }
}

@customElement("smarthome-launcher-ambient-card")
export class SmartHomeLauncherAmbientCard extends LitElement {
  static styles = ambientCardStyles;

  @property({ attribute: false }) public hass?: HassLike;
  @property({ type: Boolean, reflect: true }) public panel = false;
  @state() private _cfg: AmbientCardConfig = {};
  @state() private _now = new Date();
  @state() private _settings: Partial<AmbientSettings> = {};
  @state() private _offline = false;
  @state() private _wallpaperIndex = 0;

  private _lastSnapshot?: AmbientSnapshot;
  private _clockTimer?: number;
  private _refreshTimer?: number;
  private _wallpaperTimer?: number;
  private readonly _onOfflineChange = (ev: Event): void => {
    const detail = (ev as CustomEvent<{ offline?: boolean }>).detail;
    this._offline = detail?.offline ?? isHaOffline(this.hass, window);
  };

  public setConfig(config: AmbientCardConfig): void {
    this._cfg = { ...config };
    this._wallpaperIndex = 0;
    this._resetTimers();
  }

  public getCardSize(): number {
    return this._isKiosk() ? 10 : 4;
  }

  public connectedCallback(): void {
    super.connectedCallback();
    this._offline = isHaOffline(this.hass, window);
    window.addEventListener(OFFLINE_EVENT_NAME, this._onOfflineChange);
    this._clockTimer = window.setInterval(() => {
      this._now = new Date();
    }, 1000);
    this._resetTimers();
    void this._loadSettings();
  }

  public disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener(OFFLINE_EVENT_NAME, this._onOfflineChange);
    if (this._clockTimer !== undefined) window.clearInterval(this._clockTimer);
    if (this._refreshTimer !== undefined) window.clearInterval(this._refreshTimer);
    if (this._wallpaperTimer !== undefined) window.clearInterval(this._wallpaperTimer);
    this._clockTimer = undefined;
    this._refreshTimer = undefined;
    this._wallpaperTimer = undefined;
  }

  private _resetTimers(): void {
    if (this._refreshTimer !== undefined) window.clearInterval(this._refreshTimer);
    if (this._wallpaperTimer !== undefined) window.clearInterval(this._wallpaperTimer);
    this._refreshTimer = undefined;
    this._wallpaperTimer = undefined;
    if (!this.isConnected) return;

    const refreshSec = Math.max(5, Number(this._cfg.refresh_sec ?? 30) || 30);
    this._refreshTimer = window.setInterval(() => {
      this._now = new Date();
      if (!this._isOffline()) void this._loadSettings();
    }, refreshSec * 1000);

    const wpList = this._getWallpapers();
    if (wpList.length > 1) {
      const wpSec = Math.max(
        5,
        Number(this._cfg.wallpaper_interval_sec ?? this._settings.interval_seconds ?? 60) || 60
      );
      this._wallpaperTimer = window.setInterval(() => {
        const list = this._getWallpapers();
        if (list.length > 1) {
          this._wallpaperIndex = (this._wallpaperIndex + 1) % list.length;
        }
      }, wpSec * 1000);
    }
  }

  private _getWallpapers(): string[] {
    if (this._cfg.wallpapers?.length) return this._cfg.wallpapers;
    if (this._settings.custom_url) return [this._settings.custom_url];
    return [];
  }

  private _isKiosk(): boolean {
    return this.panel || isKioskLocation(window.location?.search ?? "");
  }

  private _isOffline(): boolean {
    return this._offline || isHaOffline(this.hass, window);
  }

  private async _loadSettings(): Promise<void> {
    if (!this.hass || this._isOffline()) return;
    try {
      const res = await this.hass.callWS<{ ok: boolean; settings?: AmbientSettings }>({
        type: "smarthome_launcher/ambient_config",
      });
      if (res?.settings) {
        this._settings = res.settings;
        this._resetTimers();
      }
    } catch {
      // Optional server settings; fall back to card config.
    }
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    super.willUpdate(changed);
    const offline = this._isOffline();
    if (!offline && this.hass) {
      this._lastSnapshot = buildAmbientSnapshot(this._cfg, this.hass, this._now);
    } else if (!this._lastSnapshot) {
      this._lastSnapshot = buildAmbientSnapshot(this._cfg, undefined, this._now);
    }
  }

  protected render() {
    const locale = this._cfg.locale || this.hass?.language || "en";
    const showSeconds = this._cfg.show_seconds ?? this._settings.show_seconds ?? false;
    const timeStr = this._now.toLocaleTimeString(locale, {
      hour: "2-digit",
      minute: "2-digit",
      ...(showSeconds ? { second: "2-digit" } : {}),
    });
    const dateStr = this._now.toLocaleDateString(locale, {
      weekday: "long",
      day: "numeric",
      month: "long",
    });

    const offline = this._isOffline();
    const snap = this._lastSnapshot ?? buildAmbientSnapshot(this._cfg, this.hass, this._now);
    const kiosk = this._isKiosk();
    const wpList = this._getWallpapers();
    const bg = wpList.length ? wpList[this._wallpaperIndex % wpList.length] : undefined;
    const rawDim = this._cfg.dim_level ?? this._settings.dim_level ?? 0;
    const dim = Math.min(0.95, Math.max(0, Number(rawDim) || 0));

    return html`
      <div
        class="frame ${kiosk ? "kiosk" : ""}"
        style=${bg ? `background-image:url('${bg}')` : ""}
      >
        <div class="scrim"></div>
        ${dim > 0 ? html`<div class="dim" style=${`opacity:${dim}`}></div>` : ""}
        <div class="row">
          <div>
            <div class="clock">${timeStr}</div>
            <div class="date">${dateStr}</div>
          </div>
          <div class="status-group">
            ${offline
              ? html`<span class="offline-pill" role="status" aria-live="polite">
                  <span class="offline-dot"></span>${OFFLINE_PILL_TEXT}
                </span>`
              : ""}
            <span class="badge">${SCENARIO_LABELS[snap.scenario]}</span>
          </div>
        </div>

        <div class="chips">
          ${snap.weather
            ? html`<div class="chip">
                <div class="chip-label">Weather</div>
                <div class="chip-value">
                  ${snap.weather.temp !== undefined ? `${snap.weather.temp}°` : snap.weather.state}
                </div>
              </div>`
            : ""}
          ${snap.rain
            ? html`<div class="chip">
                <div class="chip-label">Rain</div>
                <div class="chip-value">${snap.rain.value} ${snap.rain.unit}</div>
              </div>`
            : ""}
          ${snap.hasWarning
            ? html`<div class="chip warning">
                <div class="chip-label">Warning</div>
                <div class="chip-value">Level ${snap.warning}</div>
              </div>`
            : ""}
          ${snap.commute
            ? html`<div
                class="chip ${snap.commute.cancelled
                  ? "alert"
                  : snap.commute.delayed
                    ? "warning"
                    : ""}"
              >
                <div class="chip-label">Commute</div>
                <div class="chip-value">
                  ${snap.commute.value}${snap.commute.unit ? ` ${snap.commute.unit}` : ""}
                </div>
                ${snap.commute.cancelled
                  ? html`<div class="chip-sub">Cancellation</div>`
                  : snap.commute.delayed
                    ? html`<div class="chip-sub">Delay</div>`
                    : ""}
              </div>`
            : ""}
          ${snap.media
            ? html`<div class="chip">
                <div class="chip-label">Now Playing</div>
                <div class="chip-value">${snap.media.title}</div>
                ${snap.media.artist ? html`<div class="chip-sub">${snap.media.artist}</div>` : ""}
              </div>`
            : ""}
          ${snap.calendar
            ? html`<div class="chip">
                <div class="chip-label">Calendar</div>
                <div class="chip-value">${snap.calendar.title}</div>
              </div>`
            : ""}
          ${snap.energy
            ? html`<div class="chip">
                <div class="chip-label">Energy</div>
                <div class="chip-value">${snap.energy.value} ${snap.energy.unit}</div>
              </div>`
            : ""}
          <div class="chip">
            <div class="chip-label">Lights On</div>
            <div class="chip-value">${snap.lightsCount}</div>
          </div>
        </div>
      </div>
    `;
  }
}

export class HermesTvAmbientCard extends SmartHomeLauncherAmbientCard {}

if (typeof customElements !== "undefined" && !customElements.get("hermes-tv-ambient-card")) {
  customElements.define("hermes-tv-ambient-card", HermesTvAmbientCard);
}
