import { useMemo, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import Map from "react-map-gl";
import DeckGL from "@deck.gl/react";
import { HeatmapLayer } from "@deck.gl/aggregation-layers";
import { PolygonLayer, ScatterplotLayer } from "@deck.gl/layers";

import { api } from "../../api/client";
import { useAppStore } from "../../store/useAppStore";
import type { AccidentDTO, ClusterDTO, HotspotCellDTO, LiveEvent } from "../../types";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN as string | undefined;
const MAP_STYLE = "mapbox://styles/mapbox/dark-v11";
const FALLBACK_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json";

const INITIAL_VIEW_STATE = {
  longitude: -97.0,
  latitude: 38.5,
  zoom: 4.0,
  pitch: 35,
  bearing: 0,
  minZoom: 2,
  maxZoom: 18,
};

type ViewState = typeof INITIAL_VIEW_STATE & { padding?: any };

const RISK_BAND_RGB: Record<string, [number, number, number]> = {
  low:     [34, 211, 238],
  med:     [251, 191, 36],
  high:    [251, 113, 133],
  extreme: [244, 63, 94],
};

const SEVERITY_RGB: Record<number, [number, number, number]> = {
  1: [56, 189, 248],
  2: [129, 140, 248],
  3: [251, 191, 36],
  4: [244, 63, 94],
};

export default function MapView() {
  const [viewState, setViewState] = useState<ViewState>(INITIAL_VIEW_STATE);
  const layers = useAppStore((s) => s.layers);
  const liveEvents = useAppStore((s) => s.liveEvents);
  const sevRange = useAppStore((s) => s.severityRange);
  const hourRange = useAppStore((s) => s.hourRange);
  const weather = useAppStore((s) => s.weatherFilter);

  const bbox = useMemo(() => bboxFromViewState(viewState), [viewState]);

  const { data: accidents = [] } = useQuery({
    queryKey: ["accidents", bbox, sevRange, hourRange, weather],
    queryFn: () =>
      api.accidentsBBox({
        ...bbox,
        severity_min: sevRange[0],
        severity_max: sevRange[1],
        hour_start: hourRange[0],
        hour_end: hourRange[1],
        weather: weather || undefined,
        limit: 4000,
      }),
    refetchInterval: 12_000,
    placeholderData: keepPreviousData,
  });

  const { data: hotspots = [] } = useQuery({
    queryKey: ["hotspots-cells", bbox],
    queryFn: () => api.hotspotCells({ ...bbox, limit: 600 }),
    refetchInterval: 15_000,
    placeholderData: keepPreviousData,
  });

  const { data: clusterData } = useQuery({
    queryKey: ["clusters"],
    queryFn: () =>
      api.clusters({ algo: "dbscan", eps_km: 0.6, min_samples: 6, since_minutes: 60 * 24 * 7 }),
    refetchInterval: 30_000,
    enabled: layers.clusters,
  });

  const deckLayers = useMemo(() => {
    const out: any[] = [];

    if (layers.heatmap && accidents.length) {
      out.push(
        new HeatmapLayer({
          id: "risk-heatmap",
          data: accidents,
          getPosition: (d: AccidentDTO) => [d.lon, d.lat],
          getWeight: (d: AccidentDTO) =>
            (d.risk_score ?? d.severity / 4.0) * (1 + d.severity * 0.4),
          radiusPixels: 40,
          intensity: 1.6,
          threshold: 0.04,
          colorRange: [
            [13, 71, 161, 0],
            [22, 211, 238, 130],
            [167, 139, 250, 170],
            [251, 191, 36, 200],
            [251, 113, 133, 220],
            [244, 63, 94, 240],
          ],
        })
      );
    }

    if (layers.h3 && hotspots.length) {
      out.push(
        new PolygonLayer({
          id: "h3-cells",
          data: hotspots.filter((h) => h.boundary && h.boundary.length > 0),
          getPolygon: (d: HotspotCellDTO) => d.boundary as any,
          stroked: true,
          filled: true,
          pickable: true,
          extruded: true,
          getElevation: (d: HotspotCellDTO) => Math.min(20_000, d.event_count * 90),
          getFillColor: (d: HotspotCellDTO) => {
            const band = bandFor(d.risk_score);
            const [r, g, b] = RISK_BAND_RGB[band] ?? [148, 163, 184];
            return [r, g, b, 90];
          },
          getLineColor: (d: HotspotCellDTO) => {
            const band = bandFor(d.risk_score);
            const [r, g, b] = RISK_BAND_RGB[band] ?? [148, 163, 184];
            return [r, g, b, 200];
          },
          getLineWidth: 1,
        })
      );
    }

    if (layers.clusters && clusterData?.clusters?.length) {
      out.push(
        new ScatterplotLayer({
          id: "clusters",
          data: clusterData.clusters,
          getPosition: (d: ClusterDTO) => [d.lon, d.lat],
          getRadius: (d: ClusterDTO) => Math.max(120, d.radius_km * 1000),
          radiusUnits: "meters",
          stroked: true,
          filled: true,
          getFillColor: (d: ClusterDTO) => {
            const sev = Math.round(d.severity_avg);
            const [r, g, b] = SEVERITY_RGB[sev] ?? [148, 163, 184];
            return [r, g, b, 60];
          },
          getLineColor: [251, 191, 36, 220],
          lineWidthMinPixels: 1.4,
          pickable: true,
        })
      );
    }

    if (layers.events && liveEvents.length) {
      out.push(
        new ScatterplotLayer<LiveEvent>({
          id: "live-events-glow",
          data: liveEvents,
          getPosition: (d) => [d.lon, d.lat],
          getRadius: 9,
          radiusUnits: "pixels",
          getFillColor: (d) => {
            const [r, g, b] = SEVERITY_RGB[d.severity] ?? [34, 211, 238];
            return [r, g, b, 70];
          },
          getLineColor: (d) => {
            const [r, g, b] = SEVERITY_RGB[d.severity] ?? [34, 211, 238];
            return [r, g, b, 230];
          },
          stroked: true,
          lineWidthMinPixels: 2,
          pickable: true,
        })
      );
      out.push(
        new ScatterplotLayer<LiveEvent>({
          id: "live-events-core",
          data: liveEvents.slice(0, 12),
          getPosition: (d) => [d.lon, d.lat],
          getRadius: 3,
          radiusUnits: "pixels",
          getFillColor: [255, 255, 255, 230],
          stroked: false,
        })
      );
    }

    return out;
  }, [accidents, hotspots, clusterData, liveEvents, layers]);

  return (
    <div className="relative h-full w-full">
      <DeckGL
        viewState={viewState}
        controller={true}
        onViewStateChange={(p: any) => setViewState(p.viewState)}
        layers={deckLayers}
        getTooltip={tooltipForObject}
      >
        <Map
          mapboxAccessToken={MAPBOX_TOKEN}
          mapStyle={MAPBOX_TOKEN ? MAP_STYLE : FALLBACK_STYLE}
          reuseMaps
          attributionControl={true}
        />
      </DeckGL>

      <Legend />
      {!MAPBOX_TOKEN && <NoTokenBanner />}
    </div>
  );
}

function tooltipForObject({ object }: any) {
  if (!object) return null;
  if (object.event_count !== undefined) {
    return {
      html: `<div style="font:11px JetBrains Mono,monospace">
        <div style="color:#22d3ee">H3 ${object.h3_index}</div>
        <div>events ${object.event_count} · risk ${(object.risk_score ?? 0).toFixed(2)}</div>
        <div>avg sev ${object.avg_severity?.toFixed(2)} · max ${object.max_severity}</div>
      </div>`,
      style: { background: "rgba(10,14,22,0.95)", color: "#e2e8f0", border: "1px solid #1f2533", borderRadius: "6px" },
    };
  }
  if (object.severity !== undefined && object.start_time) {
    return {
      html: `<div style="font:11px JetBrains Mono,monospace">
        <div style="color:#fbbf24">Crash · S${object.severity}</div>
        <div>${object.city ?? ""} ${object.state ?? ""}</div>
        <div>${(object.weather_condition ?? "—")} · risk ${(object.risk_score ?? 0).toFixed(2)}</div>
      </div>`,
      style: { background: "rgba(10,14,22,0.95)", color: "#e2e8f0", border: "1px solid #1f2533", borderRadius: "6px" },
    };
  }
  if (object.size !== undefined && object.radius_km !== undefined) {
    return {
      html: `<div style="font:11px JetBrains Mono,monospace">
        <div style="color:#a78bfa">Cluster #${object.label}</div>
        <div>n=${object.size} · r=${object.radius_km.toFixed(2)}km</div>
        <div>avg sev ${object.severity_avg.toFixed(2)}</div>
      </div>`,
      style: { background: "rgba(10,14,22,0.95)", color: "#e2e8f0", border: "1px solid #1f2533", borderRadius: "6px" },
    };
  }
  return null;
}

function Legend() {
  return (
    <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg border border-ink-600 bg-ink-950/80 px-3 py-2 backdrop-blur">
      <div className="mb-1.5 font-mono text-[10px] uppercase tracking-widest text-slate-400">
        Risk band
      </div>
      <div className="flex items-center gap-2 font-mono text-[11px] text-slate-200">
        {(["low", "med", "high", "extreme"] as const).map((b) => {
          const [r, g, bv] = RISK_BAND_RGB[b];
          return (
            <span key={b} className="flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded"
                style={{ background: `rgb(${r},${g},${bv})` }}
              />
              {b}
            </span>
          );
        })}
      </div>
    </div>
  );
}

function NoTokenBanner() {
  return (
    <div className="pointer-events-none absolute right-3 top-3 max-w-[260px] rounded-lg border border-accent-amber/40 bg-ink-950/85 p-3 text-[11px] leading-snug text-accent-amber backdrop-blur">
      No <span className="font-mono">VITE_MAPBOX_TOKEN</span> set — using free Carto dark-matter
      basemap. Set the env var to enable Mapbox 3D streets.
    </div>
  );
}

function bboxFromViewState(v: ViewState) {
  // Pad ±15° at low zooms, narrow as we zoom in.
  const widthDeg = Math.max(0.5, 90 / Math.pow(2, v.zoom - 2));
  const heightDeg = widthDeg * 0.6;
  // Round to 1 decimal so query keys dedupe across small pan deltas.
  const r = (n: number) => Math.round(n * 10) / 10;
  return {
    min_lon: r(v.longitude - widthDeg),
    max_lon: r(v.longitude + widthDeg),
    min_lat: r(v.latitude - heightDeg),
    max_lat: r(v.latitude + heightDeg),
  };
}

function bandFor(score: number): string {
  if (score >= 0.8) return "extreme";
  if (score >= 0.6) return "high";
  if (score >= 0.35) return "med";
  return "low";
}
