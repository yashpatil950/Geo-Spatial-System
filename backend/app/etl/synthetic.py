"""Synthetic crash event generator.

Used when the Kaggle US Accidents CSV is not present. Produces realistic-looking
events distributed around major US metro areas with weather correlations and
diurnal severity patterns, so the ML pipeline + dashboards still work
end-to-end out of the box.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any


METROS = [
    # (city, state, lat, lon, base_radius_deg, base_severity_bias)
    ("Houston", "TX", 29.7604, -95.3698, 0.45, 0.10),
    ("Dallas", "TX", 32.7767, -96.7970, 0.40, 0.05),
    ("Austin", "TX", 30.2672, -97.7431, 0.30, 0.0),
    ("Los Angeles", "CA", 34.0522, -118.2437, 0.55, 0.15),
    ("San Francisco", "CA", 37.7749, -122.4194, 0.20, 0.05),
    ("Seattle", "WA", 47.6062, -122.3321, 0.30, 0.0),
    ("Denver", "CO", 39.7392, -104.9903, 0.30, 0.05),
    ("Chicago", "IL", 41.8781, -87.6298, 0.45, 0.10),
    ("New York", "NY", 40.7128, -74.0060, 0.35, 0.20),
    ("Atlanta", "GA", 33.7490, -84.3880, 0.40, 0.08),
    ("Miami", "FL", 25.7617, -80.1918, 0.35, 0.10),
    ("Phoenix", "AZ", 33.4484, -112.0740, 0.40, 0.05),
    ("Boston", "MA", 42.3601, -71.0589, 0.25, 0.10),
]

WEATHER_CONDITIONS = [
    ("Clear", 0.42),
    ("Cloudy", 0.18),
    ("Light Rain", 0.10),
    ("Rain", 0.08),
    ("Heavy Rain", 0.03),
    ("Fog", 0.04),
    ("Snow", 0.04),
    ("Light Snow", 0.04),
    ("Thunderstorm", 0.03),
    ("Mist", 0.04),
]

STREETS = [
    "I-10", "I-35", "I-45", "I-405", "I-95", "I-90", "US-101", "US-1", "SR-99",
    "Main St", "Broadway", "Lamar Blvd", "MoPac Expy", "Wilshire Blvd",
    "Sunset Blvd", "Sepulveda Blvd", "5th Ave", "Peachtree St",
]

WEATHER_SEVERITY_BIAS = {
    "Clear": -0.10,
    "Cloudy": -0.05,
    "Light Rain": 0.10,
    "Rain": 0.20,
    "Heavy Rain": 0.40,
    "Fog": 0.45,
    "Snow": 0.35,
    "Light Snow": 0.20,
    "Thunderstorm": 0.40,
    "Mist": 0.15,
}


def _weighted_choice(pairs: list[tuple[Any, float]]):
    total = sum(p for _, p in pairs)
    r = random.uniform(0, total)
    upto = 0.0
    for value, p in pairs:
        upto += p
        if r <= upto:
            return value
    return pairs[-1][0]


def _diurnal_bias(hour: int) -> float:
    # Two peaks: morning (7-9) + evening (16-19), trough mid-day & overnight.
    if 7 <= hour <= 9:
        return 0.25
    if 16 <= hour <= 19:
        return 0.30
    if 0 <= hour <= 4:
        return 0.20  # late-night high severity
    return 0.0


def _sample_severity(bias: float) -> int:
    weights = [
        (1, max(0.05, 0.45 - bias)),
        (2, 0.35),
        (3, max(0.05, 0.15 + bias * 0.5)),
        (4, max(0.02, 0.05 + bias * 0.5)),
    ]
    return _weighted_choice(weights)


def generate_events(n: int = 50_000, seed: int | None = 17) -> list[dict[str, Any]]:
    if seed is not None:
        random.seed(seed)
    now = datetime.now(timezone.utc)
    events: list[dict[str, Any]] = []
    for i in range(n):
        city, state, lat0, lon0, radius_deg, sev_bias = random.choice(METROS)
        lat = lat0 + random.gauss(0, radius_deg * 0.4)
        lon = lon0 + random.gauss(0, radius_deg * 0.4)
        weather = _weighted_choice(WEATHER_CONDITIONS)
        weather_bias = WEATHER_SEVERITY_BIAS.get(weather, 0.0)

        # Time skewed across last 90 days
        delta_min = random.uniform(0, 90 * 24 * 60)
        ts = now - timedelta(minutes=delta_min)
        diurnal = _diurnal_bias(ts.hour)

        severity = _sample_severity(sev_bias + weather_bias + diurnal)
        sunrise_sunset = "Day" if 6 <= ts.hour <= 19 else "Night"

        events.append(
            dict(
                source_id=f"SYN-{i:08d}",
                severity=severity,
                start_time=ts.isoformat(),
                end_time=(ts + timedelta(minutes=random.randint(10, 90))).isoformat(),
                lat=lat,
                lon=lon,
                street=random.choice(STREETS),
                city=city,
                state=state,
                timezone="US/Central",
                temperature_f=random.gauss(62, 18),
                humidity_pct=random.uniform(20, 95),
                visibility_mi=max(0.1, random.gauss(8.0 if weather == "Clear" else 3.5, 2.0)),
                wind_speed_mph=max(0.0, random.gauss(8, 6)),
                precipitation_in=max(0.0, random.gauss(0.0 if weather in ("Clear", "Cloudy") else 0.3, 0.3)),
                pressure_in=random.gauss(29.9, 0.4),
                weather_condition=weather,
                traffic_signal=random.random() < 0.25,
                junction=random.random() < 0.30,
                crossing=random.random() < 0.10,
                stop=random.random() < 0.08,
                roundabout=random.random() < 0.01,
                railway=random.random() < 0.02,
                sunrise_sunset=sunrise_sunset,
            )
        )
    return events
