export type RiskBand = "low" | "med" | "high" | "extreme";

export interface AccidentDTO {
  id: number;
  source_id: string | null;
  severity: number;
  start_time: string;
  lat: number;
  lon: number;
  h3_r7: string;
  h3_r8: string;
  city?: string | null;
  state?: string | null;
  weather_condition?: string | null;
  temperature_f?: number | null;
  visibility_mi?: number | null;
  sunrise_sunset?: string | null;
  predicted_severity?: number | null;
  risk_score?: number | null;
  risk_band?: RiskBand | null;
  is_streamed?: boolean | null;
}

export interface HotspotCellDTO {
  h3_index: string;
  resolution: number;
  lat: number;
  lon: number;
  event_count: number;
  avg_severity: number;
  max_severity: number;
  risk_score: number;
  last_event_at: string | null;
  boundary?: number[][];
}

export interface ClusterDTO {
  label: number;
  size: number;
  lat: number;
  lon: number;
  severity_avg: number;
  radius_km: number;
}

export interface KpiDTO {
  total_events: number;
  high_severity_events: number;
  distinct_states: number;
  distinct_cities: number;
  avg_severity: number;
  last_event_at: string | null;
  streaming_events_5m: number;
  streaming_events_15m: number;
  streaming_events_60m: number;
  avg_risk_score_5m: number;
}

export interface SeverityBucket { severity: number; count: number; }
export interface HourlyBucket { hour: number; count: number; avg_severity: number; }
export interface WeatherBucket { weather_condition: string; count: number; avg_severity: number; }
export interface DangerousRoad {
  street: string; city: string | null; state: string | null;
  event_count: number; avg_severity: number; risk_score: number;
}

export interface LiveEvent {
  id?: number;
  source_id?: string;
  severity: number;
  start_time: string;
  lat: number;
  lon: number;
  city?: string | null;
  state?: string | null;
  weather_condition?: string | null;
  risk_score?: number | null;
  risk_band?: RiskBand | null;
  h3_r7: string;
}
