import { LitElement, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { AmbientSettings, HassLike } from "../../types";
import {
  SCENARIO_LABELS,
  getActiveLights,
  getActiveMedia,
  resolveActiveScenario,
} from "./ambient-scenarios";
import { ambientCardStyles } from "./ambient-styles";

export interface AmbientCardConfig {
  title?: string;
  locale?: string;
  weather_entity?: string;
  precipitation_entity?: string;
  warning_entity?: string;
  energy_entity?: string;
  transit_entities?: string[];
  media_entities?: string[];
  calendar_entities?: string[];
  excluded_lights?: string[];
  mode_helper_entity?: string;
  wallpapers?: string[];
  show_seconds?: boolean;
  dim_level?: number;
}

@customElement("smarthome-launcher-ambient-card")
export class SmartHomeLauncherAmbientCard extends LitElement {
  static styles = ambientCardStyles;

  @property({ attribute: false }) public hass?: HassLike;
  @state() private _cfg: AmbientCardConfig = {};
  @state() private _now = new Date();
  @state() private _settings: Partial<AmbientSettings> = {};
  private _timer?: number;

  public setConfig(config: AmbientCardConfig): void {
    this._cfg = { ...config };
  }

  public connectedCallback(): void {
    super.connectedCallback();
    this._timer = window.setInterval(() => {
      this._now = new Date();
    }, 1000);
    void this._loadSettings();
  }

  public disconnectedCallback(): void {
    super.disconnectedCallback();
    if (this._timer !== undefined) window.clearInterval(this._timer);
  }

  private async _loadSettings(): Promise<void> {
    if (!this.hass) return;
    try {
      const res = await this.hass.callWS<{ ok: boolean; settings?: AmbientSettings }>({
        type: "smarthome_launcher/ambient_config",
      });
      if (res?.settings) this._settings = res.settings;
    } catch {
      // Optional server settings; fall back to card config.
    }
  }

  private _stateVal(entityId?: string): string | undefined {
    if (!entityId || !this.hass) return undefined;
    const st = this.hass.states[entityId];
    return st && st.state !== "unknown" && st.state !== "unavailable" ? st.state : undefined;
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

    const media = getActiveMedia(this.hass, this._cfg.media_entities ?? []);
    const warning = this._stateVal(this._cfg.warning_entity);
    const hasWarning = Boolean(warning && warning !== "0" && warning !== "none");
    const manualMode = this._stateVal(this._cfg.mode_helper_entity);
    const { scenario } = resolveActiveScenario({
      manual: manualMode,
      hasMedia: media !== null,
      hasWarning,
      hour: this._now.getHours(),
    });

    const weather = this._cfg.weather_entity ? this.hass?.states[this._cfg.weather_entity] : undefined;
    const temp = weather?.attributes?.temperature;
    const energy = this._stateVal(this._cfg.energy_entity);
    const energyUnit = this._cfg.energy_entity
      ? String(this.hass?.states[this._cfg.energy_entity]?.attributes?.unit_of_measurement ?? "W")
      : "W";
    const lights = getActiveLights(this.hass, this._cfg.excluded_lights ?? []);
    const bg = this._cfg.wallpapers?.[0];

    return html`
      <div class="frame" style=${bg ? `background-image:url('${bg}')` : ""}>
        <div class="scrim"></div>
        <div class="row">
          <div>
            <div class="clock">${timeStr}</div>
            <div class="date">${dateStr}</div>
          </div>
          <span class="badge">${SCENARIO_LABELS[scenario]}</span>
        </div>

        <div class="chips">
          ${weather
            ? html`<div class="chip">
                <div class="chip-label">Weather</div>
                <div class="chip-value">${temp !== undefined ? `${temp}°` : weather.state}</div>
              </div>`
            : ""}
          ${hasWarning
            ? html`<div class="chip warning">
                <div class="chip-label">Warning</div>
                <div class="chip-value">Level ${warning}</div>
              </div>`
            : ""}
          ${media
            ? html`<div class="chip">
                <div class="chip-label">Now Playing</div>
                <div class="chip-value">${media.title}</div>
              </div>`
            : ""}
          ${energy
            ? html`<div class="chip">
                <div class="chip-label">Energy</div>
                <div class="chip-value">${energy} ${energyUnit}</div>
              </div>`
            : ""}
          <div class="chip">
            <div class="chip-label">Lights On</div>
            <div class="chip-value">${lights.length}</div>
          </div>
        </div>
      </div>
    `;
  }
}
