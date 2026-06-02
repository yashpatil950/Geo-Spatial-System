import type {
  AccidentDTO,
  ClusterDTO,
  DangerousRoad,
  HotspotCellDTO,
  HourlyBucket,
  KpiDTO,
  SeverityBucket,
  WeatherBucket,
} from "../types";

const RAW_API_BASE = import.meta.env.VITE_API_BASE || "";
const RAW_WS_BASE  = import.meta.env.VITE_WS_BASE  || "";

export const API_BASE = RAW_API_BASE.replace(/\/$/, "");
export const WS_BASE  = (RAW_WS_BASE || API_BASE.replace(/^http/, "ws")).replace(/\/$/, "");

type QueryParams = Record<string, string | number | boolean | undefined | null>;

async function get<T>(path: string, params?: QueryParams | object): Promise<T> {
  const url = new URL(`${API_BASE}${path}`, window.location.origin);
  if (params) {
    for (const [k, v] of Object.entries(params as Record<string, unknown>)) {
      if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, String(v));
    }
  }
  const res = await fetch(url.toString(), { credentials: "omit" });
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return (await res.json()) as T;
}

export interface MLStatus {
  model_loaded: boolean;
  model_path: string;
  schema?: {
    feature_columns?: string[];
    classes?: number[];
    algo?: string;
    metrics?: { macro_f1?: number; macro_auc_ovr?: number };
    rows_trained?: number;
  } | null;
}

export interface StreamWindow {
  window_label: string;
  window_seconds: number;
  event_count: number;
  high_severity_count: number;
  avg_risk_score: number;
  last_updated: string;
}

export interface AccidentsBBoxParams {
  min_lon: number; min_lat: number; max_lon: number; max_lat: number;
  severity_min?: number; severity_max?: number; weather?: string;
  hour_start?: number; hour_end?: number; limit?: number;
}

export interface HotspotCellsParams {
  min_lon?: number; min_lat?: number; max_lon?: number; max_lat?: number; limit?: number;
}

export interface ClustersParams {
  algo?: "dbscan" | "hdbscan";
  eps_km?: number;
  min_samples?: number;
  since_minutes?: number;
}

export interface ClustersResponse {
  algo: string;
  params: Record<string, number>;
  input_points: number;
  clusters: ClusterDTO[];
}

export const api = {
  kpi: () => get<KpiDTO>("/api/analytics/kpi"),
  severity: () => get<SeverityBucket[]>("/api/analytics/severity"),
  hourly: () => get<HourlyBucket[]>("/api/analytics/hourly"),
  weather: () => get<WeatherBucket[]>("/api/analytics/weather"),
  dangerousRoads: (limit = 25) =>
    get<DangerousRoad[]>("/api/analytics/dangerous-roads", { limit }),
  streamWindows: () => get<StreamWindow[]>("/api/analytics/stream-windows"),

  accidentsBBox: (p: AccidentsBBoxParams) =>
    get<AccidentDTO[]>("/api/accidents", p),

  recentStream: (limit = 50) =>
    get<AccidentDTO[]>("/api/accidents/recent-stream", { limit }),

  hotspotCells: (p?: HotspotCellsParams) =>
    get<HotspotCellDTO[]>("/api/hotspots/cells", p),

  clusters: (p: ClustersParams) =>
    get<ClustersResponse>("/api/hotspots/clusters", p),

  mlStatus: () => get<MLStatus>("/api/ml/status"),
};
