import { html, nothing, type TemplateResult } from "lit";
import {
  fmtNumber,
  fmtPercent,
  fmtValue,
  renderBarComparison,
  renderSparklineSvg,
} from "@faserf/ha-ui";
import type { AmbientSettings, HassLike, LauncherDevice, LauncherUpdateItem } from "../../types";

export type LauncherActionFn = (
  entryId: string,
  action: string,
  data?: Record<string, unknown>
) => Promise<void>;

type UpdateExtra = LauncherUpdateItem & {
  phase?: string;
  status_message?: string;
  last_error?: string;
  release_summary?: string;
};

export function renderKpis(devices: LauncherDevice[]): TemplateResult {
  const online = devices.filter((d) => d.online).length;
  const availUpdates = devices.reduce(
    (sum, d) => sum + d.updates.filter((u) => u.update_available).length,
    0
  );
  const cpuVals = devices
    .map((d) => d.vitals.cpu_percent)
    .filter((v): v is number => typeof v === "number");
  const avgCpu = cpuVals.length ? cpuVals.reduce((a, b) => a + b, 0) / cpuVals.length : null;
  const ramVals = devices
    .map((d) => d.vitals.ram_percent)
    .filter((v): v is number => typeof v === "number");
  const avgRam = ramVals.length ? ramVals.reduce((a, b) => a + b, 0) / ramVals.length : null;

  return html`
    <section class="kpi-grid" aria-label="Launcher Fleet KPIs">
      <div class="kpi">
        <span class="kpi-label">Devices Online</span>
        <span class="kpi-val">${fmtNumber(online)} / ${fmtNumber(devices.length)}</span>
        <span class="kpi-sub">${fmtPercent(devices.length ? online / devices.length : 0)} reachable</span>
      </div>
      <div class="kpi">
        <span class="kpi-label">Pending Updates</span>
        <span class="kpi-val">${fmtNumber(availUpdates)}</span>
        <span class="kpi-sub">${availUpdates > 0 ? "Action available" : "All up to date"}</span>
      </div>
      <div class="kpi">
        <span class="kpi-label">Avg CPU Load</span>
        <span class="kpi-val">${avgCpu !== null ? fmtPercent(avgCpu / 100) : fmtValue(null)}</span>
        <span class="kpi-sub">Across active TV/kiosk hosts</span>
      </div>
      <div class="kpi">
        <span class="kpi-label">Avg Memory</span>
        <span class="kpi-val">${avgRam !== null ? fmtPercent(avgRam / 100) : fmtValue(null)}</span>
        <span class="kpi-sub">Live companion telemetry</span>
      </div>
    </section>
  `;
}

export function renderOverview(
  devices: LauncherDevice[],
  onAction: LauncherActionFn
): TemplateResult {
  const cpuSeries = devices
    .map((d) => d.vitals.cpu_percent)
    .filter((v): v is number => typeof v === "number");
  const sparkData = cpuSeries.length >= 2 ? cpuSeries : [cpuSeries[0] ?? 18, (cpuSeries[0] ?? 18) + 4];
  const barItems = devices.map((d) => ({
    label: d.device_name,
    value: Number(d.vitals.ram_percent ?? 0),
    displayValue: d.vitals.ram_percent != null ? fmtPercent(d.vitals.ram_percent / 100) : "—",
    color: d.online ? "var(--faserf-accent)" : "var(--faserf-err)",
  }));

  return html`
    ${renderKpis(devices)}
    <div class="grid">
      <div class="card chart-row">
        <div class="row">
          <strong>Fleet CPU Profile</strong>
          <span class="meta">${fmtNumber(devices.length)} nodes</span>
        </div>
        ${renderSparklineSvg(sparkData, { width: 320, height: 64, color: "var(--faserf-accent)", label: "Fleet CPU profile" })}
      </div>
      <div class="card chart-row">
        <strong>Memory Utilization</strong>
        ${renderBarComparison(barItems, { maxItems: 8, defaultColor: "var(--faserf-accent)" })}
      </div>
    </div>
    <div class="grid">
      ${devices.map(
        (d) => html`
          <article class="card">
            <div class="row">
              <strong>${d.device_name}</strong>
              <span class="pill ${d.online ? "" : "offline"}">
                ${d.online ? (d.active_transport ?? "online") : "offline"}
              </span>
            </div>
            <p class="meta">
              ${d.device_class} · v${fmtValue(d.launcher_version)} · ${d.foreground_app ?? "idle"}
            </p>
            <p class="meta">
              CPU ${d.vitals.cpu_percent != null ? fmtPercent(d.vitals.cpu_percent / 100) : "—"} ·
              RAM ${d.vitals.ram_percent != null ? fmtPercent(d.vitals.ram_percent / 100) : "—"} ·
              Free ${d.vitals.storage_free_percent != null ? fmtPercent(d.vitals.storage_free_percent / 100) : "—"}
            </p>
            <div class="actions">
              <button class="primary" @click=${() => onAction(d.entry_id, "check_updates")}>Check Updates</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "HOME" })}>Home</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "WAKEUP" })}>Wake</button>
            </div>
          </article>
        `
      )}
    </div>
  `;
}

export function renderRemote(
  devices: LauncherDevice[],
  onAction: LauncherActionFn
): TemplateResult {
  return html`
    <div class="grid">
      ${devices.map(
        (d) => html`
          <article class="card">
            <div class="row">
              <strong>${d.device_name}</strong>
              <span class="pill ${d.online ? "" : "offline"}">${d.online ? "ready" : "offline"}</span>
            </div>
            <div class="dpad">
              <div></div>
              <button @click=${() => onAction(d.entry_id, "key", { key: "DPAD_UP" })}>Up</button>
              <div></div>
              <button @click=${() => onAction(d.entry_id, "key", { key: "DPAD_LEFT" })}>Left</button>
              <button class="primary" @click=${() => onAction(d.entry_id, "key", { key: "DPAD_CENTER" })}>OK</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "DPAD_RIGHT" })}>Right</button>
              <div></div>
              <button @click=${() => onAction(d.entry_id, "key", { key: "DPAD_DOWN" })}>Down</button>
              <div></div>
            </div>
            <div class="actions">
              <button @click=${() => onAction(d.entry_id, "key", { key: "BACK" })}>Back</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "HOME" })}>Home</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "VOLUME_DOWN" })}>Vol -</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "VOLUME_UP" })}>Vol +</button>
              <button @click=${() => onAction(d.entry_id, "key", { key: "MEDIA_PLAY_PAUSE" })}>Play/Pause</button>
            </div>
          </article>
        `
      )}
    </div>
  `;
}

export function renderUpdates(
  devices: LauncherDevice[],
  onAction: LauncherActionFn
): TemplateResult {
  return html`
    <div class="grid">
      ${devices.map((d) => {
        const avail = d.updates.filter((u) => u.update_available).length;
        return html`
          <article class="card">
            <div class="row">
              <strong>${d.device_name} (${fmtNumber(avail)} available)</strong>
              <div class="actions">
                <button @click=${() => onAction(d.entry_id, "check_updates")}>Check</button>
                ${avail > 0
                  ? html`<button class="primary" @click=${() => onAction(d.entry_id, "update_all")}>Update All</button>`
                  : nothing}
              </div>
            </div>
            ${d.updates.map((u) => {
              const extra = u as UpdateExtra;
              return html`
                <div class="update-item">
                  <div class="row">
                    <span>${u.name} (${fmtValue(u.installed_version)} → ${fmtValue(u.latest_version)})</span>
                    ${u.in_progress
                      ? html`<span class="pill warn">${extra.phase ?? "Installing"} ${fmtPercent((u.progress ?? 0) / 100)}</span>`
                      : u.update_available
                        ? html`<button @click=${() => onAction(d.entry_id, "install_update", { id: u.id, version: u.latest_version })}>Install</button>`
                        : html`<span class="pill">OK</span>`}
                  </div>
                  ${extra.last_error ? html`<small class="err-text">${extra.last_error}</small>` : nothing}
                  ${extra.status_message && u.in_progress ? html`<small class="meta">${extra.status_message}</small>` : nothing}
                  ${extra.release_summary
                    ? html`<details><summary class="meta">Release notes</summary><pre class="notes">${extra.release_summary}</pre></details>`
                    : nothing}
                </div>
              `;
            })}
          </article>
        `;
      })}
    </div>
  `;
}

export function renderKiosk(
  ambient: AmbientSettings,
  onChange: (next: AmbientSettings) => void,
  onSave: () => Promise<void>
): TemplateResult {
  return html`
    <section class="card">
      <strong>Ambient Kiosk Settings</strong>
      <div class="field">
        <label for="ambient-interval">Interval (seconds)</label>
        <input
          id="ambient-interval"
          type="number"
          min="10"
          .value=${String(ambient.interval_seconds)}
          @change=${(e: Event) => {
            onChange({ ...ambient, interval_seconds: Number((e.target as HTMLInputElement).value) || 60 });
          }}
        />
      </div>
      <div class="field">
        <label for="ambient-dim">Dim level</label>
        <input
          id="ambient-dim"
          type="number"
          step="0.05"
          min="0"
          max="0.95"
          .value=${String(ambient.dim_level)}
          @change=${(e: Event) => {
            onChange({ ...ambient, dim_level: Number((e.target as HTMLInputElement).value) || 0 });
          }}
        />
      </div>
      <div class="field">
        <label for="ambient-source">Wallpaper source</label>
        <select
          id="ambient-source"
          .value=${ambient.wallpaper_source}
          @change=${(e: Event) => {
            onChange({ ...ambient, wallpaper_source: (e.target as HTMLSelectElement).value });
          }}
        >
          <option value="all">All sources</option>
          <option value="unsplash">Curated landscapes</option>
          <option value="local">Local media</option>
          <option value="custom">Custom URL</option>
        </select>
      </div>
      <div class="field">
        <label for="ambient-spatial-depth">3D Spatial Depth</label>
        <select
          id="ambient-spatial-depth"
          .value=${ambient.spatial_depth_mode ?? "subtle"}
          @change=${(e: Event) => {
            const val = (e.target as HTMLSelectElement).value as "off" | "subtle" | "cinema";
            onChange({ ...ambient, spatial_depth_mode: val });
          }}
        >
          <option value="off">Off (Flat)</option>
          <option value="subtle">Subtle (Default)</option>
          <option value="cinema">Cinema Depth</option>
        </select>
      </div>
      <div class="actions">
        <button class="primary" @click=${onSave}>Save Ambient Settings</button>
      </div>
    </section>
  `;
}

export function renderDiagnostics(hass?: HassLike): TemplateResult {
  const entities = Object.values(hass?.states ?? {})
    .filter((s) => s.entity_id.includes("smarthome_launcher") || s.entity_id.includes("launcher"))
    .slice(0, 40);

  return html`
    <section class="card">
      <div class="row">
        <strong>Integration Diagnostics</strong>
        <span class="meta">${fmtNumber(entities.length)} entities</span>
      </div>
      ${entities.length === 0
        ? html`<p class="meta">No launcher entities reported by Home Assistant yet.</p>`
        : html`
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Entity ID</th>
                    <th>State</th>
                    <th>Friendly Name</th>
                  </tr>
                </thead>
                <tbody>
                  ${entities.map(
                    (e) => html`
                      <tr>
                        <td>${e.entity_id}</td>
                        <td>${fmtValue(e.state)}</td>
                        <td>${fmtValue(e.attributes?.friendly_name as string | undefined)}</td>
                      </tr>
                    `
                  )}
                </tbody>
              </table>
            </div>
          `}
    </section>
  `;
}

export function renderAbout(): TemplateResult {
  return html`
    <section class="card">
      <strong>Smart Home Launcher Integration</strong>
      <p class="meta">Hybrid transport: Companion (:8765) → Android TV Remote v2 → ADB TCP / Wireless Debugging.</p>
      <p class="meta">Includes dynamic Update Store entities, native Ambilight/Wallpaper sync, and zero-copy HA auth.</p>
    </section>
  `;
}
