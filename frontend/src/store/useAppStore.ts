import { create } from "zustand";
import type { LiveEvent } from "../types";

export type LayerKey = "heatmap" | "h3" | "clusters" | "events";

interface AppState {
  layers: Record<LayerKey, boolean>;
  toggleLayer: (k: LayerKey) => void;

  hourRange: [number, number];
  setHourRange: (r: [number, number]) => void;

  severityRange: [number, number];
  setSeverityRange: (r: [number, number]) => void;

  weatherFilter: string;
  setWeatherFilter: (s: string) => void;

  liveEvents: LiveEvent[];
  pushLive: (e: LiveEvent) => void;

  wsConnected: boolean;
  setWsConnected: (b: boolean) => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  layers: { heatmap: true, h3: true, clusters: false, events: true },
  toggleLayer: (k) =>
    set((s) => ({ layers: { ...s.layers, [k]: !s.layers[k] } })),

  hourRange: [0, 23],
  setHourRange: (r) => set({ hourRange: r }),

  severityRange: [1, 4],
  setSeverityRange: (r) => set({ severityRange: r }),

  weatherFilter: "",
  setWeatherFilter: (s) => set({ weatherFilter: s }),

  liveEvents: [],
  pushLive: (e) => {
    const next = [e, ...get().liveEvents].slice(0, 80);
    set({ liveEvents: next });
  },

  wsConnected: false,
  setWsConnected: (b) => set({ wsConnected: b }),
}));
