from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CrashEvent(BaseModel):
    """Raw crash event published to the `crash-events` Kafka topic."""

    source_id: str
    severity: int
    start_time: datetime
    lat: float
    lon: float
    city: Optional[str] = None
    state: Optional[str] = None
    street: Optional[str] = None
    weather_condition: Optional[str] = None
    temperature_f: Optional[float] = None
    humidity_pct: Optional[float] = None
    visibility_mi: Optional[float] = None
    wind_speed_mph: Optional[float] = None
    precipitation_in: Optional[float] = None
    pressure_in: Optional[float] = None
    traffic_signal: Optional[bool] = False
    junction: Optional[bool] = False
    crossing: Optional[bool] = False
    sunrise_sunset: Optional[str] = None


class RiskPrediction(BaseModel):
    source_id: str
    predicted_severity: int
    risk_score: float
    risk_band: str
    feature_hash: Optional[str] = None


class StreamMetricsOut(BaseModel):
    window_label: str
    window_seconds: int
    event_count: int
    high_severity_count: int
    avg_risk_score: float
    last_updated: datetime


class LiveEventOut(BaseModel):
    """Lightweight live-feed payload pushed over WebSocket / SSE."""

    id: int
    source_id: Optional[str]
    severity: int
    start_time: datetime
    lat: float
    lon: float
    city: Optional[str]
    state: Optional[str]
    weather_condition: Optional[str]
    risk_score: Optional[float]
    risk_band: Optional[str]
    h3_r7: str
