from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AccidentIn(BaseModel):
    source_id: Optional[str] = None
    severity: int = Field(..., ge=1, le=4)
    start_time: datetime
    end_time: Optional[datetime] = None
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)

    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    timezone: Optional[str] = None

    temperature_f: Optional[float] = None
    humidity_pct: Optional[float] = None
    visibility_mi: Optional[float] = None
    wind_speed_mph: Optional[float] = None
    precipitation_in: Optional[float] = None
    weather_condition: Optional[str] = None
    pressure_in: Optional[float] = None

    traffic_signal: Optional[bool] = False
    junction: Optional[bool] = False
    crossing: Optional[bool] = False
    stop: Optional[bool] = False
    roundabout: Optional[bool] = False
    railway: Optional[bool] = False

    sunrise_sunset: Optional[str] = None


class AccidentOut(BaseModel):
    id: int
    source_id: Optional[str]
    severity: int
    start_time: datetime
    lat: float
    lon: float
    h3_r7: str
    h3_r8: str
    city: Optional[str]
    state: Optional[str]
    weather_condition: Optional[str]
    temperature_f: Optional[float]
    visibility_mi: Optional[float]
    sunrise_sunset: Optional[str]
    predicted_severity: Optional[int]
    risk_score: Optional[float]
    risk_band: Optional[str]
    is_streamed: Optional[bool]


class AccidentGeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: dict
    properties: dict


class AccidentBBoxQuery(BaseModel):
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float
    severity_min: int = 1
    severity_max: int = 4
    weather: Optional[str] = None
    hour_start: Optional[int] = None
    hour_end: Optional[int] = None
    limit: int = 5000
