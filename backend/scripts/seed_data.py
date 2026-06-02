"""Seed PostGIS with synthetic crash events (or a CSV slice).

Usage:
    python scripts/seed_data.py --rows 30000
    python scripts/seed_data.py --csv /data/raw/us_accidents.csv --rows 50000
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import pandas as pd

from app.database import get_async_session
from app.etl.ingest import ingest_event
from app.etl.synthetic import generate_events


async def _seed(events: list[dict]) -> int:
    n = 0
    async with get_async_session() as s:
        for i, ev in enumerate(events):
            await ingest_event(s, ev, is_streamed=False)
            n += 1
            if (i + 1) % 1000 == 0:
                print(f"  inserted {i + 1}")
    return n


def _from_csv(path: str, rows: int) -> list[dict]:
    df = pd.read_csv(path, low_memory=False, nrows=rows)
    rename = {
        "Severity": "severity", "Start_Time": "start_time", "End_Time": "end_time",
        "Start_Lat": "lat", "Start_Lng": "lon", "Street": "street",
        "City": "city", "State": "state", "Timezone": "timezone",
        "Temperature(F)": "temperature_f", "Humidity(%)": "humidity_pct",
        "Visibility(mi)": "visibility_mi", "Wind_Speed(mph)": "wind_speed_mph",
        "Precipitation(in)": "precipitation_in", "Pressure(in)": "pressure_in",
        "Weather_Condition": "weather_condition", "Traffic_Signal": "traffic_signal",
        "Junction": "junction", "Crossing": "crossing", "Stop": "stop",
        "Roundabout": "roundabout", "Railway": "railway",
        "Sunrise_Sunset": "sunrise_sunset", "ID": "source_id",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    df = df.dropna(subset=["lat", "lon", "severity", "start_time"])
    return df.to_dict(orient="records")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=int, default=20_000)
    p.add_argument("--csv", default=None)
    args = p.parse_args()

    if args.csv and Path(args.csv).exists():
        print(f"[seed] loading {args.rows} rows from {args.csv}")
        events = _from_csv(args.csv, args.rows)
    else:
        print(f"[seed] generating {args.rows} synthetic events")
        events = generate_events(args.rows)

    n = asyncio.run(_seed(events))
    print(f"[seed] inserted {n} events")


if __name__ == "__main__":
    main()
