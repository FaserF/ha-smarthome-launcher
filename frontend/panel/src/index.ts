import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { AmbientSettings, HassLike, LauncherDevice } from "../../types";

type TabId = "overview" | "remote" | "updates" | "kiosk" | "about";

@customElement("smarthome-launcher-panel")
export class SmartHomeLauncherPanel extends LitElement {
  static styles = css`
    :host {
      display: block;
      min-height: 100vh;
      padding: 20px;
      background: var(--primary-background-color, #0f172a);
      color: var(--primary-text-color, #f8fafc);
      font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
    }
    header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 16px;
    }
    h1 {
      margin: 0;
      font-size: 1.4rem;
    }
    nav {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    button {
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 10px;
      padding: 8px 14px;
      background: rgba(255, 255, 255, 0.06);
      color: inherit;
      cursor: pointer;
    }
    button.active {
      background: var(--primary-color, #38bdf8);
      color: #0b1120;
      border-color: transparent;
      font-weight: 600;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
      gap: 14px;
    }
    .card {
      background: var(--card-background-color, #1e293b);
      border-radius: 14px;
      padding: 16px;
      border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.75rem;
      background: rgba(56, 189, 248, 0.2);
      color: #7dd3fc;
    }
    .offline {
      background: rgba(239, 68, 68, 0.2);
      color: #fca5a5;
    }
    .row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-top: 8px;
    }
  `;

  @property({ attribute: false }) public hass?: HassLike;
  @state() private _tab: TabId = "overview";
  @state() private _devices: LauncherDevice[] = [];
  @state() private _ambient: AmbientSettings = {
    interval_seconds: 60,
    wallpaper_source: "all",
    custom_url: "",
    show_weather: true,
    show_energy: true,
    show_calendar: true,
    show_media: true,
    show_updates: true,
    show_seconds: false,
    energy_saver: true,
    dim_level: 0.35,
  };
  @state() private _status = "";

  public connectedCallback(): void {
    super.connectedCallback();
    void this._refresh();
  }

  private async _refresh(): Promise<void> {
    if (!this.hass) return;
    const snap = await this.hass.callWS<{ ok: boolean; devices: LauncherDevice[] }>({
      type: "smarthome_launcher/devices_snapshot",
    });
    if (snap?.devices) this._devices = snap.devices;
    const amb = await this.hass.callWS<{ ok: boolean; settings: AmbientSettings }>({
      type: "smarthome_launcher/ambient_config",
    });
    if (amb?.settings) this._ambient = amb.settings;
  }

  private async _action(entryId: string, action: string, data: Record<string, unknown> = {}): Promise<void> {
    if (!this.hass) return;
    await this.hass.callWS({ type: "smarthome_launcher/device_action", entry_id: entryId, action, data });
    this._status = `Executed ${action}`;
    await this._refresh();
  }

  private async _saveAmbient(): Promise<void> {
    if (!this.hass) return;
    const res = await this.hass.callWS<{ ok: boolean; settings: AmbientSettings }>({
      type: "smarthome_launcher/ambient_config",
      settings: this._ambient,
    });
    if (res?.settings) this._ambient = res.settings;
    this._status = "Ambient settings saved";
  }

  protected render() {
    return html`
      <header>
        <div>
          <h1>Smart Home Launcher</h1>
          ${this._status ? html`<small>${this._status}</small>` : ""}
        </div>
        <nav>
          ${(["overview", "remote", "updates", "kiosk", "about"] as TabId[]).map(
            (t) =>
              html`<button class=${this._tab === t ? "active" : ""} @click=${() => (this._tab = t)}>
                ${t.toUpperCase()}
              </button>`
          )}
          <button @click=${() => this._refresh()}>Refresh</button>
        </nav>
      </header>
      ${this._tab === "overview" ? this._renderOverview() : ""}
      ${this._tab === "remote" ? this._renderRemote() : ""}
      ${this._tab === "updates" ? this._renderUpdates() : ""}
      ${this._tab === "kiosk" ? this._renderKiosk() : ""}
      ${this._tab === "about" ? this._renderAbout() : ""}
    `;
  }

  private _renderOverview() {
    if (!this._devices.length) {
      return html`<div class="card">No devices paired yet. Add a Smart Home Launcher entry in Integrations.</div>`;
    }
    return html`<div class="grid">
      ${this._devices.map(
        (d) => html`<div class="card">
          <div class="row">
            <strong>${d.device_name}</strong>
            <span class="badge ${d.online ? "" : "offline"}">${d.online ? d.active_transport ?? "online" : "offline"}</span>
          </div>
          <p>${d.device_class} · ${d.launcher_version ?? "—"} · ${d.foreground_app ?? "idle"}</p>
          <p>CPU ${d.vitals.cpu_percent ?? "—"}% · RAM ${d.vitals.ram_percent ?? "—"}% · Free ${d.vitals.storage_free_percent ?? "—"}%</p>
          <div class="row">
            <button @click=${() => this._action(d.entry_id, "check_updates")}>Check Updates</button>
            <button @click=${() => this._action(d.entry_id, "key", { key: "HOME" })}>Home</button>
          </div>
        </div>`
      )}
    </div>`;
  }

  private _renderRemote() {
    return html`<div class="grid">
      ${this._devices.map(
        (d) => html`<div class="card">
          <strong>${d.device_name}</strong>
          <div class="row">
            <button @click=${() => this._action(d.entry_id, "key", { key: "DPAD_UP" })}>Up</button>
            <button @click=${() => this._action(d.entry_id, "key", { key: "DPAD_CENTER" })}>OK</button>
            <button @click=${() => this._action(d.entry_id, "key", { key: "DPAD_DOWN" })}>Down</button>
          </div>
          <div class="row">
            <button @click=${() => this._action(d.entry_id, "key", { key: "BACK" })}>Back</button>
            <button @click=${() => this._action(d.entry_id, "key", { key: "HOME" })}>Home</button>
            <button @click=${() => this._action(d.entry_id, "key", { key: "MEDIA_PLAY_PAUSE" })}>Play/Pause</button>
          </div>
        </div>`
      )}
    </div>`;
  }

  private _renderUpdates() {
    return html`<div class="grid">
      ${this._devices.map(
        (d) => html`<div class="card">
          <strong>${d.device_name} (${d.updates.filter((u) => u.update_available).length} available)</strong>
          ${d.updates.map(
            (u) => html`<div class="row">
              <span>${u.name} (${u.installed_version ?? "?"} → ${u.latest_version ?? "?"})</span>
              ${u.update_available
                ? html`<button @click=${() => this._action(d.entry_id, "install_update", { id: u.id, version: u.latest_version })}>Install</button>`
                : html`<span class="badge">OK</span>`}
            </div>`
          )}
        </div>`
      )}
    </div>`;
  }

  private _renderKiosk() {
    return html`<div class="card">
      <strong>Ambient Kiosk Settings</strong>
      <div class="row">
        <label>Interval (s)</label>
        <input type="number" .value=${String(this._ambient.interval_seconds)} @change=${(e: Event) => {
          this._ambient = { ...this._ambient, interval_seconds: Number((e.target as HTMLInputElement).value) || 60 };
        }} />
      </div>
      <div class="row">
        <label>Dim level</label>
        <input type="number" step="0.05" min="0" max="0.95" .value=${String(this._ambient.dim_level)} @change=${(e: Event) => {
          this._ambient = { ...this._ambient, dim_level: Number((e.target as HTMLInputElement).value) || 0 };
        }} />
      </div>
      <div class="row">
        <button @click=${() => this._saveAmbient()}>Save Ambient Settings</button>
      </div>
    </div>`;
  }

  private _renderAbout() {
    return html`<div class="card">
      <strong>Smart Home Launcher Integration</strong>
      <p>Hybrid transport: Companion (:8765) → Android TV Remote v2 → ADB TCP/Wireless Debugging.</p>
      <p>Includes dynamic Update Store entities, native Ambilight/Wallpaper sync, and zero-copy HA auth.</p>
    </div>`;
  }
}
