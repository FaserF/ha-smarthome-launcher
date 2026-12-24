import { css } from "lit";

export const launcherPanelStyles = css`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--faserf-bg, var(--primary-background-color));
    color: var(--faserf-text, var(--primary-text-color));
    font-family: var(--faserf-font-sans, system-ui, -apple-system, sans-serif);
    box-sizing: border-box;
  }

  .shell {
    max-width: 1440px;
    margin: 0 auto;
    padding: var(--faserf-space-md, 1rem);
    display: flex;
    flex-direction: column;
    gap: var(--faserf-space-md, 1rem);
  }

  .topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: var(--faserf-space-sm, 0.75rem);
    padding-bottom: var(--faserf-space-sm, 0.75rem);
    border-bottom: 1px solid var(--faserf-border);
  }

  .brand {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .brand h1 {
    margin: 0;
    font-size: 1.35rem;
    font-weight: 700;
    letter-spacing: -0.02em;
  }

  .brand small {
    color: var(--faserf-text-muted);
    font-size: 0.8rem;
  }

  .tabs {
    display: flex;
    gap: var(--faserf-space-2xs, 0.25rem);
    flex-wrap: wrap;
    align-items: center;
  }

  button {
    border: 1px solid var(--faserf-border);
    border-radius: var(--faserf-radius-md, 10px);
    padding: 0.45rem 0.85rem;
    background: var(--faserf-surface-2);
    color: var(--faserf-text);
    font: inherit;
    font-size: 0.85rem;
    font-weight: 500;
    cursor: pointer;
    transition: background 140ms ease, border-color 140ms ease;
  }

  button:hover {
    background: var(--faserf-surface-3);
    border-color: var(--faserf-border-strong);
  }

  button.primary,
  button.active {
    background: var(--faserf-accent);
    color: var(--faserf-on-accent);
    border-color: transparent;
    font-weight: 600;
  }

  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: var(--faserf-space-sm, 0.75rem);
  }

  .kpi {
    background: var(--faserf-surface);
    border: 1px solid var(--faserf-border);
    border-radius: var(--faserf-radius-lg, 14px);
    padding: var(--faserf-space-md, 1rem);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .kpi-label {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--faserf-text-muted);
    font-weight: 600;
  }

  .kpi-val {
    font-size: 1.65rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
  }

  .kpi-sub {
    font-size: 0.78rem;
    color: var(--faserf-text-subtle);
    font-variant-numeric: tabular-nums;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: var(--faserf-space-sm, 0.75rem);
  }

  .card {
    background: var(--faserf-surface);
    border: 1px solid var(--faserf-border);
    border-radius: var(--faserf-radius-lg, 14px);
    padding: var(--faserf-space-md, 1rem);
    display: flex;
    flex-direction: column;
    gap: var(--faserf-space-xs, 0.5rem);
  }

  .row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--faserf-space-xs, 0.5rem);
    flex-wrap: wrap;
  }

  .actions {
    display: flex;
    gap: var(--faserf-space-xs, 0.5rem);
    flex-wrap: wrap;
  }

  .meta {
    margin: 0;
    font-size: 0.85rem;
    color: var(--faserf-text-muted);
    font-variant-numeric: tabular-nums;
  }

  .pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    background: var(--faserf-ok-soft);
    color: var(--faserf-ok);
  }

  .pill.offline {
    background: var(--faserf-err-soft);
    color: var(--faserf-err);
  }

  .pill.warn {
    background: var(--faserf-warn-soft);
    color: var(--faserf-warn);
  }

  .dpad {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: var(--faserf-space-xs, 0.5rem);
    max-width: 240px;
    margin: var(--faserf-space-xs, 0.5rem) auto;
  }

  .update-item {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding-top: var(--faserf-space-xs, 0.5rem);
    border-top: 1px solid var(--faserf-border);
  }

  .err-text {
    color: var(--faserf-err);
    font-size: 0.78rem;
  }

  .notes {
    white-space: pre-wrap;
    font-family: var(--faserf-font-mono);
    font-size: 0.75rem;
    color: var(--faserf-text-muted);
    margin: 4px 0 0;
  }

  .field {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--faserf-space-sm, 0.75rem);
    padding: 6px 0;
  }

  input[type="number"],
  select {
    background: var(--faserf-surface-2);
    color: var(--faserf-text);
    border: 1px solid var(--faserf-border);
    border-radius: var(--faserf-radius-sm, 8px);
    padding: 6px 10px;
    font: inherit;
    font-variant-numeric: tabular-nums;
  }

  .table-wrap {
    overflow-x: auto;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
  }

  th,
  td {
    text-align: left;
    padding: 8px 10px;
    border-bottom: 1px solid var(--faserf-border);
  }

  th {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--faserf-text-muted);
  }

  .chart-row {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .status-banner {
    font-size: 0.8rem;
    color: var(--faserf-info);
  }

  @media (max-width: 640px) {
    .shell {
      padding: var(--faserf-space-sm, 0.75rem);
    }
    .grid {
      grid-template-columns: 1fr;
    }
  }
`;
