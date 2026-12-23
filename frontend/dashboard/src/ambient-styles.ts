import { css } from "lit";

export const ambientCardStyles = css`
  :host {
    display: block;
    color: #f8fafc;
    font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
  }
  .frame {
    position: relative;
    min-height: 280px;
    border-radius: 18px;
    overflow: hidden;
    padding: 20px 24px;
    background: linear-gradient(145deg, #0f172a 0%, #1e293b 60%, #0b1120 100%);
    background-size: cover;
    background-position: center;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 16px;
  }
  .scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(2, 6, 23, 0.35), rgba(2, 6, 23, 0.78));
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
  .clock {
    font-size: clamp(2rem, 5vw, 3.6rem);
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
  }
  .date {
    margin-top: 6px;
    opacity: 0.8;
    font-size: 0.95rem;
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.12);
    font-size: 0.75rem;
    letter-spacing: 0.08em;
    font-weight: 600;
  }
  .chips {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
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
  .warning {
    border-color: rgba(245, 158, 11, 0.7);
    background: rgba(120, 53, 15, 0.45);
  }
`;
