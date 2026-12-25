import { css } from "lit";

/**
 * Multi-Layer 4-Plane Spatial Depth (Apple TV / visionOS-inspired) for HA Ambient Screensaver.
 * Driven by centralized `--faserf-spatial-*` tokens from `repo-template`.
 * Completely flat under `data-spatial="off"` and `@media (prefers-reduced-motion: reduce)`.
 */
export const ambientSpatialStyles = css`
  .stage[data-spatial="subtle"] {
    --sp-amp: var(--spatial-intensity, 1);
    --sp-sway: calc(1.5deg * var(--sp-amp));
    --sp-cover: calc(2.5deg * var(--sp-amp));
    --sp-drift: calc(10px * var(--sp-amp));
    --sp-shadow-card: var(
      --faserf-shadow-spatial-card,
      0 2px 6px oklch(0 0 0 / 0.2),
      0 14px 34px oklch(0 0 0 / 0.34),
      inset 0 1px 0 oklch(1 0 0 / 0.16)
    );
    --sp-shadow-hero: var(
      --faserf-shadow-spatial-hero,
      0 4px 12px oklch(0 0 0 / 0.28),
      0 24px 60px oklch(0 0 0 / 0.46),
      inset 0 1px 0 oklch(1 0 0 / 0.2)
    );
    perspective: var(--faserf-spatial-perspective, 1200px);
  }
  .stage[data-spatial="cinema"] {
    --sp-amp: var(--spatial-intensity, 1);
    --sp-sway: calc(2.4deg * var(--sp-amp));
    --sp-cover: calc(4.5deg * var(--sp-amp));
    --sp-drift: calc(18px * var(--sp-amp));
    --sp-shadow-card: 0 3px 10px oklch(0 0 0 / 0.28), 0 20px 48px oklch(0 0 0 / 0.46), inset 0 1px 0 oklch(1 0 0 / 0.22);
    --sp-shadow-hero: 0 6px 18px oklch(0 0 0 / 0.36), 0 30px 72px oklch(0 0 0 / 0.56), inset 0 1px 0 oklch(1 0 0 / 0.26);
    perspective: var(--faserf-spatial-perspective, 1200px);
  }
  .stage[data-spatial="off"] {
    --sp-amp: 0;
    --sp-sway: 0deg;
    --sp-cover: 0deg;
    --sp-drift: 0px;
  }

  /* Layer 0: Subtle opposing backdrop drift paired harmoniously with Ken Burns */
  .stage[data-spatial="subtle"] .bg.kb,
  .stage[data-spatial="cinema"] .bg.kb {
    animation: sp-bg-kb-drift var(--faserf-spatial-drift-duration, 34s) ease-in-out infinite alternate;
  }
  @keyframes sp-bg-kb-drift {
    0% { transform: scale(1.03) translate3d(calc(var(--sp-drift) * -1), calc(var(--sp-drift) * -0.45), 0); }
    50% { transform: scale(1.06) translate3d(0, calc(var(--sp-drift) * 0.35), 0); }
    100% { transform: scale(1.08) translate3d(var(--sp-drift), calc(var(--sp-drift) * -0.25), 0); }
  }

  /* Layer 1: Atmospheric depth halo & floating typography dual shadows */
  .stage[data-spatial="subtle"] .vignette::after,
  .stage[data-spatial="cinema"] .vignette::after {
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(
      ellipse 78% 58% at 50% 18%,
      oklch(0.75 0.08 235 / calc(0.11 * var(--sp-amp))),
      transparent 70%
    );
    pointer-events: none;
  }
  .stage[data-spatial="subtle"] .clock,
  .stage[data-spatial="cinema"] .clock {
    text-shadow: 0 3px 10px oklch(0 0 0 / 0.42), 0 14px 36px oklch(0 0 0 / 0.62);
  }
  .stage[data-spatial="subtle"] .w-main,
  .stage[data-spatial="cinema"] .w-main {
    text-shadow: 0 2px 8px oklch(0 0 0 / 0.42), 0 10px 26px oklch(0 0 0 / 0.56);
  }

  /* Layer 2: Floating glass cards & KPI pills with dual shadow, top specular rim & gentle 24s sway */
  .stage[data-spatial="subtle"] .content,
  .stage[data-spatial="cinema"] .content {
    transform-style: preserve-3d;
  }
  .stage[data-spatial="subtle"] .card,
  .stage[data-spatial="cinema"] .card {
    position: relative;
    overflow: hidden;
    box-shadow: var(--sp-shadow-card);
    transform-style: preserve-3d;
    will-change: transform;
    animation: sp-card-sway var(--faserf-spatial-sway-duration, 24s) ease-in-out infinite;
  }
  .stage[data-spatial="subtle"] .card:nth-child(2n),
  .stage[data-spatial="cinema"] .card:nth-child(2n) {
    animation-delay: -8s;
  }
  .stage[data-spatial="subtle"] .card:nth-child(3n),
  .stage[data-spatial="cinema"] .card:nth-child(3n) {
    animation-delay: -16s;
  }
  .stage[data-spatial="subtle"] .card::before,
  .stage[data-spatial="cinema"] .card::before,
  .stage[data-spatial="subtle"] .media-hero::before,
  .stage[data-spatial="cinema"] .media-hero::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
    background: linear-gradient(165deg, oklch(1 0 0 / 0.14) 0%, oklch(1 0 0 / 0.03) 26%, transparent 52%);
    pointer-events: none;
  }
  .stage[data-spatial="subtle"] .kpi,
  .stage[data-spatial="cinema"] .kpi,
  .stage[data-spatial="subtle"] .chip,
  .stage[data-spatial="cinema"] .chip,
  .stage[data-spatial="subtle"] .pill,
  .stage[data-spatial="cinema"] .pill {
    box-shadow: 0 2px 6px oklch(0 0 0 / 0.2), 0 10px 24px oklch(0 0 0 / 0.3), inset 0 1px 0 oklch(1 0 0 / 0.16);
  }

  /* Layer 3: Media-Hero spatial stage + angled 3D poster with tinted underglow */
  .stage[data-spatial="subtle"] .media-hero,
  .stage[data-spatial="cinema"] .media-hero {
    position: relative;
    box-shadow: var(--sp-shadow-hero);
    transform-style: preserve-3d;
    will-change: transform;
    animation: sp-hero-sway var(--faserf-spatial-sway-duration, 24s) ease-in-out infinite;
  }
  .stage[data-spatial="subtle"] .media-art,
  .stage[data-spatial="cinema"] .media-art {
    transform: rotateY(var(--sp-cover)) translateZ(16px);
    box-shadow:
      0 8px 20px oklch(0 0 0 / 0.45),
      0 22px 48px oklch(0 0 0 / 0.62),
      0 12px 32px oklch(0.68 0.16 285 / calc(0.28 * var(--sp-amp)));
    transition: transform 1.2s ease-in-out;
  }

  @keyframes sp-card-sway {
    0%, 100% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * 0.45)) rotateY(calc(var(--sp-sway) * -0.75)) translate3d(0, 0, 10px);
    }
    50% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * -0.45)) rotateY(calc(var(--sp-sway) * 0.75)) translate3d(0, -3px, 16px);
    }
  }
  @keyframes sp-hero-sway {
    0%, 100% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * 0.5)) rotateY(calc(var(--sp-sway) * -0.85)) translate3d(0, 0, 18px);
    }
    50% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * -0.4)) rotateY(calc(var(--sp-sway) * 0.85)) translate3d(0, -4px, 24px);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .stage[data-spatial] .bg.kb,
    .stage[data-spatial] .card,
    .stage[data-spatial] .media-hero,
    .stage[data-spatial] .media-art {
      animation: none !important;
      transform: none !important;
    }
  }
`;
