import { css } from "lit";

export const ambientCardStyles = css`
  :host {
    display: block;
    color: var(--ambient-fg, oklch(0.985 0.005 250));
    font-family: var(--faserf-font-sans, system-ui, -apple-system, "Segoe UI", sans-serif);
    overflow: hidden;
    background: var(--ambient-bg, oklch(0.11 0.02 260));
    --ambient-bg: oklch(0.11 0.02 260);
    --ambient-fg: oklch(0.985 0.005 250);
    --ambient-fg-muted: oklch(0.86 0.015 255);
    --ambient-surface: oklch(0.17 0.025 260 / 0.46);
    --ambient-border: oklch(1 0 0 / 0.14);
    --ambient-accent: var(--faserf-info, oklch(0.75 0.14 235));
    --ambient-ok: var(--faserf-ok, oklch(0.76 0.15 160));
    --ambient-warn: var(--faserf-warn, oklch(0.82 0.15 80));
    --ambient-media: oklch(0.76 0.14 295);
    --ambient-pure-white: oklch(1 0 0);
    --ambient-pure-black: oklch(0 0 0);
  }
  :host([panel]),
  :host(.kiosk) {
    position: fixed;
    inset: 0;
    z-index: 9;
    width: 100vw;
    height: 100vh;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 360px;
    overflow: hidden;
    background: var(--ambient-bg);
  }
  :host([panel]) .stage,
  :host(.kiosk) .stage {
    min-height: 100vh;
  }
  .bg {
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center;
    opacity: 0;
    transition: opacity 1.4s ease-in-out;
    will-change: transform, opacity;
  }
  .bg.show { opacity: 1; }
  .bg-video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; pointer-events: none; transition: opacity 1.2s ease-in-out; }
  .bg.kb { animation: kb 34s linear infinite alternate; }
  .live-icon { display: inline-block; }
  .bg.dim-art {
    filter: blur(8px) brightness(0.58) saturate(1.15);
    transform: scale(1.06);
  }
  @keyframes kb {
    from { transform: scale(1); }
    to { transform: scale(1.06); }
  }
  .vignette {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(2, 6, 23, 0.44) 0%, rgba(2, 6, 23, 0.14) 42%, rgba(2, 6, 23, 0.66) 100%);
    pointer-events: none;
  }
  .vignette.night {
    background: radial-gradient(circle at 50% 45%, rgba(2, 6, 23, 0.55) 0%, rgba(2, 6, 23, 0.92) 85%);
  }
  .dim {
    position: absolute;
    inset: 0;
    background: var(--ambient-pure-black);
    pointer-events: none;
    transition: opacity 1s ease;
  }
  .content {
    position: relative;
    z-index: 2;
    height: 100%;
    box-sizing: border-box;
    padding: 2.6rem 3.4rem 1.8rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
    transition: transform 2s ease-in-out;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 2rem;
  }
  .badge-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.55rem;
    margin-bottom: 0.55rem;
  }
  .mode-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.72rem;
    letter-spacing: 0.1em;
    font-weight: 700;
    text-transform: uppercase;
    color: rgba(226, 232, 240, 0.85);
    background: rgba(15, 23, 42, 0.17);
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-radius: 999px;
    padding: 0.22rem 0.7rem;
    backdrop-filter: blur(10px);
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.55);
  }
  .offline-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.22rem 0.75rem;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.74);
    border: 1px solid rgba(251, 191, 36, 0.45);
    color: var(--ambient-warn);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.01em;
    backdrop-filter: blur(10px);
  }
  .offline-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--ambient-warn);
    box-shadow: 0 0 8px rgba(251, 191, 36, 0.8);
    animation: pulse-dot 2s ease-in-out infinite;
  }
  @keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
  .clock-wrap {
    display: flex;
    align-items: baseline;
    gap: 0.25rem;
    line-height: 0.94;
    font-variant-numeric: tabular-nums;
  }
  .clock {
    font-size: clamp(4.2rem, 8.2vw, 7.2rem);
    font-weight: 700;
    letter-spacing: -0.04em;
    text-shadow: 0 4px 22px rgba(0, 0, 0, 0.55);
  }
  .clock.hero {
    font-size: clamp(6rem, 13vw, 11rem);
    font-weight: 300;
    letter-spacing: -0.05em;
  }
  .sec {
    font-size: clamp(1.8rem, 3vw, 2.8rem);
    font-weight: 500;
    color: rgba(203, 213, 225, 0.85);
  }
  .date {
    font-size: clamp(1.15rem, 1.9vw, 1.65rem);
    color: rgba(226, 232, 240, 0.92);
    margin-top: 0.4rem;
    font-weight: 500;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.5);
  }
  .weather { text-align: right; max-width: 46%; }
  .w-main {
    font-size: clamp(2rem, 3.6vw, 3.1rem);
    font-weight: 700;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.55);
  }
  .w-sub {
    font-size: clamp(0.96rem, 1.35vw, 1.2rem);
    color: rgba(226, 232, 240, 0.9);
    margin-top: 0.2rem;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 0.45rem;
    margin-top: 0.55rem;
  }
  .chip {
    background: rgba(15, 23, 42, 0.17);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.11);
    padding: 0.3rem 0.72rem;
    border-radius: 10px;
    font-size: 0.94rem;
    color: var(--ambient-fg);
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.55);
  }
  .warn {
    background: rgba(185, 28, 28, 0.76);
    border-color: rgba(248, 113, 113, 0.78);
    color: var(--ambient-pure-white);
    font-weight: 700;
  }
  .mid {
    display: flex;
    flex-wrap: wrap;
    gap: 0.9rem;
    align-items: center;
    margin: auto 0 0.25rem;
  }
  .pill {
    background: rgba(11, 17, 32, 0.18);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(56, 189, 248, 0.26);
    border-radius: 14px;
    padding: 0.7rem 1.25rem;
    font-size: clamp(1rem, 1.45vw, 1.22rem);
    font-weight: 600;
    color: var(--ambient-fg);
    max-width: 48vw;
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.55);
  }
  .pill.media { border-color: rgba(167, 139, 250, 0.55); }
  .pill.energy { border-color: rgba(52, 211, 153, 0.5); }
  .pill.alert {
    border-color: rgba(251, 191, 36, 0.65);
    background: rgba(120, 53, 15, 0.52);
  }
  .pill.alert.critical {
    border-color: rgba(248, 113, 113, 0.78);
    background: rgba(127, 29, 29, 0.62);
  }
  .insights {
    display: grid;
    grid-template-columns: minmax(0, 760px);
    gap: 1rem;
    margin-top: auto;
    margin-bottom: 0.45rem;
  }
  .mid + .insights { margin-top: 0; }
  .insights.split { grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); }
  .card {
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, rgba(15, 23, 42, 0.22), rgba(11, 17, 32, 0.16));
    backdrop-filter: blur(14px) saturate(1.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 20px;
    padding: 1.05rem 1.35rem;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.10);
  }
  .card.urgent { background: linear-gradient(155deg, rgba(69, 10, 10, 0.42), rgba(28, 12, 18, 0.30)); border-color: rgba(248, 113, 113, 0.45); }
  .snap-thumb { width: 92px; height: 68px; border-radius: 10px; object-fit: cover; flex-shrink: 0; border: 1px solid rgba(255, 255, 255, 0.18); }
  .live-track { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: rgba(255, 255, 255, 0.1); }
  .live-fill { height: 100%; background: var(--ambient-accent); transition: width 0.6s ease; }
  .rot-dots { display: flex; gap: 5px; margin-top: 0.45rem; align-items: center; }
  .rot-dot { width: 5px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.28); }
  .rot-dot.active { width: 14px; background: var(--ambient-accent); }
  .card-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
  }
  .card-body { flex: 1; min-width: 0; }
  .qr-box {
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.2rem;
  }
  .qr-img {
    width: 68px;
    height: 68px;
    border-radius: 8px;
    background: var(--ambient-pure-white);
    padding: 2px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
    image-rendering: pixelated;
  }
  .qr-lbl {
    font-size: 0.62rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: rgba(226, 232, 240, 0.72);
    font-weight: 700;
  }
  .cat {
    font-size: 0.78rem;
    letter-spacing: 0.08em;
    font-weight: 800;
    text-transform: uppercase;
    font-family: inherit;
  }
  .ctitle {
    font-size: clamp(1.12rem, 1.65vw, 1.5rem);
    font-weight: 700;
    margin: 0.35rem 0 0.3rem;
    color: var(--ambient-pure-white);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .csub {
    font-size: clamp(0.9rem, 1.15vw, 1.06rem);
    color: rgba(226, 232, 240, 0.88);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .media-hero {
    display: flex;
    align-items: center;
    gap: 2.4rem;
    margin: auto 0;
    background: rgba(11, 17, 32, 0.34);
    backdrop-filter: blur(18px);
    border: 1.2px solid rgba(167, 139, 250, 0.48);
    border-radius: 26px;
    padding: 2rem 2.4rem;
    max-width: 82vw;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.5);
  }
  .media-hero.is-paused {
    border-color: rgba(251, 191, 36, 0.45);
  }
  .media-art {
    width: clamp(150px, 16vw, 230px);
    height: clamp(150px, 21vw, 290px);
    border-radius: 18px;
    object-fit: cover;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.62);
    flex-shrink: 0;
  }
  .media-meta { flex: 1; min-width: 0; }
  .media-badges {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-bottom: 0.6rem;
  }
  .media-src {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: var(--ambient-media);
    background: rgba(167, 139, 250, 0.16);
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-radius: 999px;
    padding: 0.24rem 0.78rem;
    font-weight: 700;
  }
  .media-status {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 700;
    border-radius: 999px;
    padding: 0.24rem 0.78rem;
    border: 1px solid rgba(255, 255, 255, 0.16);
  }
  .media-status.playing {
    color: var(--ambient-ok);
    background: rgba(52, 211, 153, 0.16);
    border-color: rgba(52, 211, 153, 0.4);
  }
  .media-status.paused {
    color: var(--ambient-warn);
    background: rgba(251, 191, 36, 0.16);
    border-color: rgba(251, 191, 36, 0.42);
  }
  .status-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: currentColor;
  }
  .media-title {
    font-size: clamp(1.7rem, 3vw, 2.7rem);
    font-weight: 800;
    color: var(--ambient-pure-white);
    line-height: 1.12;
  }
  .media-sub {
    font-size: clamp(1.05rem, 1.5vw, 1.38rem);
    color: var(--ambient-fg-muted);
    margin-top: 0.45rem;
  }
  .media-progress { margin-top: 1.2rem; }
  .progress-wrap {
    height: 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    overflow: hidden;
  }
  .progress-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--ambient-accent), var(--ambient-media));
    border-radius: 999px;
    transition: width 1s linear;
  }
  .progress-times {
    display: flex;
    justify-content: space-between;
    margin-top: 0.42rem;
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
    color: var(--ambient-fg-muted);
    font-weight: 600;
  }
  .night-center { margin: auto; text-align: center; }
  .energy-grid {
    display: grid;
    grid-template-columns: 1.1fr 1.6fr;
    gap: 1.4rem;
    margin: auto 0;
  }
  .power-big {
    font-size: clamp(3rem, 5.8vw, 5rem);
    font-weight: 800;
    color: var(--ambient-ok);
    line-height: 1;
    margin: 0.5rem 0;
  }
  .list-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.7rem;
  }
  .bottom {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
  }
  .kpi-groups {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    flex-wrap: wrap;
  }
  .kpis {
    display: flex;
    flex-wrap: wrap;
    gap: 0.55rem;
    align-items: center;
  }
  .kpi {
    background: rgba(11, 17, 32, 0.16);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-radius: 11px;
    padding: 0.4rem 0.85rem;
    font-size: 0.98rem;
    font-weight: 600;
    color: var(--ambient-fg);
    white-space: nowrap;
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.55);
  }
  .kpi.pinned {
    border-color: rgba(56, 189, 248, 0.26);
    background: rgba(11, 17, 32, 0.20);
  }
  .credit {
    font-size: 0.8rem;
    color: rgba(226, 232, 240, 0.72);
    white-space: nowrap;
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.6);
  }
  @media (max-width: 900px) {
    .content { padding: 1.4rem; }
    .insights, .insights.wide, .energy-grid { grid-template-columns: 1fr; }
    .weather { max-width: 100%; text-align: left; }
    .chips { justify-content: flex-start; }
    .top, .media-hero { flex-direction: column; max-width: 100%; }
  }
`;
