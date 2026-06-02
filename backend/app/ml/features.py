"""Feature engineering for crash severity / risk prediction.

The pipeline mirrors the columns available in the US Accidents (Kaggle) dataset
and the streaming `CrashEvent` Pydantic schema, so train-time and serve-time
feature construction stay in lockstep.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Iterable

import numpy as np
import pandas as pd


NUMERIC_COLUMNS = [
    "lat",
    "lon",
    "temperature_f",
    "humidity_pct",
    "visibility_mi",
    "wind_speed_mph",
    "precipitation_in",
    "pressure_in",
]

BOOLEAN_COLUMNS = [
    "traffic_signal",
    "junction",
    "crossing",
    "stop",
    "roundabout",
    "railway",
]

CYCLICAL_TIME_COLUMNS = ["hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos"]

CATEGORICAL_COLUMNS = ["weather_condition", "sunrise_sunset", "state"]

FEATURE_COLUMNS = NUMERIC_COLUMNS + BOOLEAN_COLUMNS + CYCLICAL_TIME_COLUMNS + CATEGORICAL_COLUMNS


WEATHER_PENALTIES: dict[str, float] = {
    "Clear": 0.0,
    "Fair": 0.05,
    "Cloudy": 0.10,
    "Mostly Cloudy": 0.10,
    "Partly Cloudy": 0.08,
    "Overcast": 0.12,
    "Light Rain": 0.30,
    "Rain": 0.45,
    "Heavy Rain": 0.60,
    "Drizzle": 0.25,
    "Light Snow": 0.40,
    "Snow": 0.55,
    "Heavy Snow": 0.75,
    "Fog": 0.65,
    "Mist": 0.45,
    "Haze": 0.30,
    "Thunderstorm": 0.70,
    "T-Storm": 0.65,
    "Hail": 0.80,
}


def weather_penalty(weather: str | None) -> float:
    if not weather:
        return 0.10
    for key, val in WEATHER_PENALTIES.items():
        if key.lower() in weather.lower():
            return val
    return 0.15


def _cyclical(values: np.ndarray, period: int) -> tuple[np.ndarray, np.ndarray]:
    radians = 2 * np.pi * (values % period) / period
    return np.sin(radians), np.cos(radians)


def _expand_time(series: pd.Series) -> pd.DataFrame:
    s = pd.to_datetime(series, errors="coerce", utc=True)
    hour = s.dt.hour.fillna(0).astype(int).values
    dow = s.dt.dayofweek.fillna(0).astype(int).values
    month = s.dt.month.fillna(1).astype(int).values
    h_sin, h_cos = _cyclical(hour, 24)
    d_sin, d_cos = _cyclical(dow, 7)
    m_sin, m_cos = _cyclical(month, 12)
    return pd.DataFrame(
        {
            "hour_sin": h_sin,
            "hour_cos": h_cos,
            "dow_sin": d_sin,
            "dow_cos": d_cos,
            "month_sin": m_sin,
            "month_cos": m_cos,
        }
    )


def build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Build feature frame from a DataFrame with raw event columns."""
    out = pd.DataFrame()
    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(df.get(col), errors="coerce")
    for col in BOOLEAN_COLUMNS:
        if col in df.columns:
            out[col] = df[col].astype("boolean").astype("Int8").fillna(0).astype(np.int8)
        else:
            out[col] = 0
    out = pd.concat([out.reset_index(drop=True), _expand_time(df["start_time"]).reset_index(drop=True)], axis=1)
    for col in CATEGORICAL_COLUMNS:
        out[col] = df.get(col, pd.Series([None] * len(df))).astype("string").fillna("unknown")
    return out[FEATURE_COLUMNS]


def build_feature_row(event: dict[str, Any]) -> pd.DataFrame:
    """Single-event feature builder used during inference."""
    return build_feature_frame(pd.DataFrame([event]))


def severity_targets(df: pd.DataFrame) -> np.ndarray:
    return df["severity"].astype(int).clip(1, 4).values
