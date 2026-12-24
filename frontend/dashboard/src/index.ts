import "./ambient-card";
import "./remote-card";

export {
  HermesTvAmbientCard,
  SmartHomeLauncherAmbientCard,
  type AmbientCardConfig,
  type AmbientSnapshot,
} from "./ambient-card";
export { SmartHomeLauncherRemoteCard } from "./remote-card";

declare global {
  interface Window {
    customCards?: Array<{ type: string; name: string; description: string }>;
  }
}

window.customCards = window.customCards || [];
window.customCards.push(
  {
    type: "smarthome-launcher-ambient-card",
    name: "Smart Home Launcher Ambient Card",
    description: "Generic 10-foot ambient kiosk card with configurable entities and scenarios.",
  },
  {
    type: "smarthome-launcher-remote-card",
    name: "Smart Home Launcher Remote Card",
    description: "Responsive D-Pad, media, volume, and app launcher remote card.",
  }
);
