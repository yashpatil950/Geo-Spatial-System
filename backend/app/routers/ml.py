from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from ..config import get_settings
from ..ml.inference import RiskModel

router = APIRouter(prefix="/api/ml", tags=["ml"])

_settings = get_settings()
_model = RiskModel(_settings.ml_model_path, _settings.ml_feature_schema_path)


class PredictIn(BaseModel):
    severity: int = 2
    lat: float
    lon: float
    start_time: str
    weather_condition: str | None = None
    temperature_f: float | None = None
    humidity_pct: float | None = None
    visibility_mi: float | None = None
    wind_speed_mph: float | None = None
    precipitation_in: float | None = None
    pressure_in: float | None = None
    traffic_signal: bool = False
    junction: bool = False
    crossing: bool = False
    sunrise_sunset: str | None = None
    state: str | None = None


@router.get("/status")
def status() -> dict[str, Any]:
    import json
    from pathlib import Path

    schema = None
    if Path(_settings.ml_feature_schema_path).exists():
        with open(_settings.ml_feature_schema_path) as f:
            schema = json.load(f)
    return {
        "model_loaded": _model.is_loaded,
        "model_path": _settings.ml_model_path,
        "schema": schema,
    }


@router.post("/predict")
def predict(payload: PredictIn) -> dict[str, Any]:
    return _model.predict(payload.model_dump())
