import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { HassLike } from "../../types";

export interface RemoteCardConfig {
  title?: string;
  remote_entity: string;
  media_player_entity?: string;
  apps?: Array<{ label: string; package: string }>;
}

@customElement("smarthome-launcher-remote-card")
export class SmartHomeLauncherRemoteCard extends LitElement {
  static styles = css`
    :host {
      display: block;
    }
    .card {
      background: var(--ha-card-background, var(--faserf-surface));
      color: var(--faserf-text);
      border: 1px solid var(--faserf-border);
      border-radius: var(--faserf-radius-lg, 16px);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .title {
      font-weight: 600;
      font-size: 1rem;
    }
    .dpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      max-width: 240px;
      margin: 0 auto;
    }
    .row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: center;
    }
    button {
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 10px;
      background: rgba(255, 255, 255, 0.06);
      color: inherit;
      padding: 10px 14px;
      cursor: pointer;
      font-weight: 500;
    }
    button:hover {
      background: rgba(255, 255, 255, 0.14);
    }
    .ok {
      background: var(--faserf-accent, var(--primary-color));
      color: var(--faserf-on-accent);
      border-color: transparent;
      font-weight: 700;
    }
  `;

  @property({ attribute: false }) public hass?: HassLike;
  @state() private _cfg: RemoteCardConfig = { remote_entity: "" };

  public setConfig(config: RemoteCardConfig): void {
    if (!config.remote_entity) {
      throw new Error("remote_entity is required");
    }
    this._cfg = { ...config };
  }

  private async _send(command: string): Promise<void> {
    if (!this.hass || !this._cfg.remote_entity) return;
    await this.hass.callService("remote", "send_command", {
      entity_id: this._cfg.remote_entity,
      command,
    });
  }

  private async _launch(pkg: string): Promise<void> {
    if (!this.hass) return;
    if (this._cfg.media_player_entity) {
      await this.hass.callService("media_player", "select_source", {
        entity_id: this._cfg.media_player_entity,
        source: pkg,
      });
      return;
    }
    await this.hass.callService("remote", "turn_on", {
      entity_id: this._cfg.remote_entity,
      activity: pkg,
    });
  }

  protected render() {
    return html`
      <div class="card">
        ${this._cfg.title ? html`<div class="title">${this._cfg.title}</div>` : ""}
        <div class="row">
          <button @click=${() => this._send("POWER")}>Power</button>
          <button @click=${() => this._send("HOME")}>Home</button>
          <button @click=${() => this._send("BACK")}>Back</button>
        </div>
        <div class="dpad">
          <div></div>
          <button @click=${() => this._send("DPAD_UP")}>▲</button>
          <div></div>
          <button @click=${() => this._send("DPAD_LEFT")}>◀</button>
          <button class="ok" @click=${() => this._send("DPAD_CENTER")}>OK</button>
          <button @click=${() => this._send("DPAD_RIGHT")}>▶</button>
          <div></div>
          <button @click=${() => this._send("DPAD_DOWN")}>▼</button>
          <div></div>
        </div>
        <div class="row">
          <button @click=${() => this._send("VOLUME_DOWN")}>Vol -</button>
          <button @click=${() => this._send("MUTE")}>Mute</button>
          <button @click=${() => this._send("VOLUME_UP")}>Vol +</button>
        </div>
        <div class="row">
          <button @click=${() => this._send("MEDIA_PREVIOUS")}>Prev</button>
          <button @click=${() => this._send("MEDIA_PLAY_PAUSE")}>Play/Pause</button>
          <button @click=${() => this._send("MEDIA_NEXT")}>Next</button>
        </div>
        ${this._cfg.apps?.length
          ? html`<div class="row">
              ${this._cfg.apps.map(
                (a) => html`<button @click=${() => this._launch(a.package)}>${a.label}</button>`
              )}
            </div>`
          : ""}
      </div>
    `;
  }
}
