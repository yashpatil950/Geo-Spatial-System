from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class HotspotCellOut(BaseModel):
    h3_index: str
    resolution: int
    lat: float
    lon: float
    event_count: int
    avg_severity: float
    max_severity: int
    risk_score: float
    last_event_at: Optional[datetime] = None


class SeverityBucket(BaseModel):
    severity: int
    count: int


class HourlyBucket(BaseModel):
    hour: int
    count: int
    avg_severity: float


class WeatherBucket(BaseModel):
    weather_condition: str
    count: int
    avg_severity: float


class DangerousRoadOut(BaseModel):
    street: str
    city: Optional[str]
    state: Optional[str]
    event_count: int
    avg_severity: float
    risk_score: float


class KpiSnapshot(BaseModel):
    total_events: int
    high_severity_events: int
    distinct_states: int
    distinct_cities: int
    avg_severity: float
    last_event_at: Optional[datetime] = None
    streaming_events_5m: int
    streaming_events_15m: int
    streaming_events_60m: int
    avg_risk_score_5m: float
