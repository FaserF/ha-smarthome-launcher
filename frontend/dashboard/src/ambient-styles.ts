import { css } from "lit";

export const ambientCardStyles = css`
  :host {
    display: block;
    color: #f8fafc;
    font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
  }
  :host([panel]),
  :host(.kiosk) {
    min-height: 100vh;
    background: #020617;
  }
  .frame {
    position: relative;
    min-height: 280px;
    border-radius: 18px;
    overflow: hidden;
    padding: 20px 24px;
    background-color: #020617;
    background-image: linear-gradient(145deg, #0f172a 0%, #1e293b 60%, #0b1120 100%);
    background-size: cover;
    background-position: center;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 16px;
    box-sizing: border-box;
    transition: background-image 0.8s ease-in-out;
  }
  .frame.kiosk {
    min-height: 100vh;
    border-radius: 0;
    padding: clamp(24px, 4vw, 56px);
  }
  .scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(2, 6, 23, 0.35), rgba(2, 6, 23, 0.78));
    pointer-events: none;
  }
  .dim {
    position: absolute;
    inset: 0;
    background: #020617;
    pointer-events: none;
  }
  .row {
    position: relative;
    z-index: 1;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    flex-wrap: wrap;
  }
  .status-group {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    flex-wrap: wrap;
  }
  .clock {
    font-size: clamp(2rem, 5vw, 3.6rem);
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  .frame.kiosk .clock {
    font-size: clamp(3.2rem, 8vw, 6.4rem);
  }
  .date {
    margin-top: 6px;
    opacity: 0.82;
    font-size: 0.95rem;
  }
  .frame.kiosk .date {
    font-size: clamp(1.1rem, 2vw, 1.5rem);
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.14);
    font-size: 0.75rem;
    letter-spacing: 0.08em;
    font-weight: 600;
    backdrop-filter: blur(8px);
  }
  .offline-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(251, 191, 36, 0.45);
    color: #fde68a;
    font-size: 0.75rem;
    font-weight: 500;
    letter-spacing: 0.01em;
    backdrop-filter: blur(10px);
  }
  .offline-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #fbbf24;
    box-shadow: 0 0 8px rgba(251, 191, 36, 0.8);
    animation: pulse-dot 2s ease-in-out infinite;
  }
  @keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
  .chips {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
  }
  .frame.kiosk .chips {
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
  }
  .chip {
    background: rgba(15, 23, 42, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 12px;
    backdrop-filter: blur(8px);
  }
  .chip-label {
    font-size: 0.72rem;
    opacity: 0.7;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  .chip-value {
    margin-top: 4px;
    font-size: 1rem;
    font-weight: 600;
  }
  .chip-sub {
    margin-top: 2px;
    font-size: 0.75rem;
    opacity: 0.82;
  }
  .warning {
    border-color: rgba(245, 158, 11, 0.7);
    background: rgba(120, 53, 15, 0.45);
  }
  .alert {
    border-color: rgba(239, 68, 68, 0.75);
    background: rgba(127, 29, 29, 0.48);
  }
`;
