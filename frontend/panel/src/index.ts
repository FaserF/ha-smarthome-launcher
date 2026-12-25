import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import {
  haChartStyles,
  haUiTokens,
  renderAsyncView,
} from "@faserf/ha-ui";
import type { AmbientSettings, HassLike, LauncherDevice } from "../../types";
import { launcherPanelStyles } from "./styles";
import {
  renderAbout,
  renderDiagnostics,
  renderKiosk,
  renderOverview,
  renderRemote,
  renderUpdates,
} from "./views";

type TabId = "overview" | "remote" | "updates" | "kiosk" | "diagnostics" | "about";

@customElement("smarthome-launcher-panel")
export class SmartHomeLauncherPanel extends LitElement {
  static styles = [haUiTokens, haChartStyles, launcherPanelStyles];

  @property({ attribute: false }) public hass?: HassLike;
  @state() private _tab: TabId = "overview";
  @state() private _devices: LauncherDevice[] = [];
  @state() private _loading = false;
  @state() private _errorMessage = "";
  private _loadedOnce = false;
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
    spatial_depth_mode: "subtle",
  };
  @state() private _status = "";

  public connectedCallback(): void {
    super.connectedCallback();
    if (this.hass && !this._loadedOnce) {
      this._loadedOnce = true;
      void this._refresh();
    }
  }

  protected updated(changed: Map<PropertyKey, unknown>): void {
    if (changed.has("hass") && this.hass && !this._loadedOnce) {
      this._loadedOnce = true;
      void this._refresh();
    }
  }

  private async _refresh(): Promise<void> {
    if (!this.hass) {
      this._loading = false;
      return;
    }
    this._loading = true;
    this._errorMessage = "";
    try {
      const snap = await this.hass.callWS<{ ok: boolean; devices: LauncherDevice[] }>({
        type: "smarthome_launcher/devices_snapshot",
      });
      this._devices = snap?.devices ?? [];
      const amb = await this.hass.callWS<{ ok: boolean; settings: AmbientSettings }>({
        type: "smarthome_launcher/ambient_config",
      });
      if (amb?.settings) this._ambient = amb.settings;
    } catch (err) {
      this._errorMessage = err instanceof Error ? err.message : String(err);
    } finally {
      this._loading = false;
    }
  }

  private readonly _action = async (
    entryId: string,
    action: string,
    data: Record<string, unknown> = {}
  ): Promise<void> => {
    if (!this.hass) return;
    await this.hass.callWS({ type: "smarthome_launcher/device_action", entry_id: entryId, action, data });
    this._status = `Executed ${action}`;
    await this._refresh();
  };

  private readonly _saveAmbient = async (): Promise<void> => {
    if (!this.hass) return;
    const res = await this.hass.callWS<{ ok: boolean; settings: AmbientSettings }>({
      type: "smarthome_launcher/ambient_config",
      settings: this._ambient,
    });
    if (res?.settings) this._ambient = res.settings;
    this._status = "Ambient settings saved";
  };

  protected render() {
    const tabs: Array<{ id: TabId; label: string }> = [
      { id: "overview", label: "Overview" },
      { id: "remote", label: "Remote" },
      { id: "updates", label: "Updates" },
      { id: "kiosk", label: "Kiosk" },
      { id: "diagnostics", label: "Diagnostics" },
      { id: "about", label: "About" },
    ];

    return html`
      <div class="shell">
        <header class="topbar">
          <div class="brand">
            <h1>Smart Home Launcher</h1>
            ${this._status ? html`<small class="status-banner">${this._status}</small>` : html`<small>TV & Kiosk Fleet Control</small>`}
          </div>
          <nav class="tabs" aria-label="Panel Navigation">
            ${tabs.map(
              (t) =>
                html`<button
                  class=${this._tab === t.id ? "active" : ""}
                  @click=${() => (this._tab = t.id)}
                >
                  ${t.label}
                </button>`
            )}
            <button @click=${() => this._refresh()}>Refresh</button>
          </nav>
        </header>
        ${this._tab === "kiosk"
          ? renderKiosk(
              this._ambient,
              (next) => {
                this._ambient = next;
              },
              this._saveAmbient
            )
          : this._tab === "diagnostics"
            ? renderDiagnostics(this.hass)
            : this._tab === "about"
              ? renderAbout()
              : renderAsyncView(
                  {
                    loading: this._loading,
                    error: this._errorMessage || undefined,
                    data: this._devices,
                    emptyHeading: "No launcher devices paired",
                    emptyDescription: "Add a Smart Home Launcher entry in Integrations to manage TV and kiosk hosts.",
                    errorHeading: "Failed to load launcher devices",
                  },
                  {
                    onRetry: () => void this._refresh(),
                    renderData: (devices) => {
                      if (this._tab === "remote") return renderRemote(devices, this._action);
                      if (this._tab === "updates") return renderUpdates(devices, this._action);
                      return renderOverview(devices, this._action);
                    },
                  }
                )}
        ${nothing}
      </div>
    `;
  }
}
