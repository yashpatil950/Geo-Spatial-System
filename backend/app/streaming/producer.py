"""Kafka producer simulator — replays historical crashes as a live stream.

Three replay modes (env: STREAM_REPLAY_MODE):
  * accelerated  - fixed rate from STREAM_RATE_HZ (default for sims/demos)
  * realtime     - sleep equal to inter-arrival gap of source timestamps
  * burst        - random short bursts to simulate incident clusters

Reads from /data/raw/us_accidents.csv when present; otherwise falls back
to the synthetic event generator.
"""
from __future__ import annotations

import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd
from kafka import KafkaProducer

from app.config import get_settings
from app.etl.synthetic import generate_events


def _default_serializer(value):
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _build_producer(bootstrap: str) -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=bootstrap,
        value_serializer=lambda v: json.dumps(v, default=_default_serializer).encode(),
        key_serializer=lambda k: k.encode() if isinstance(k, str) else k,
        retries=8,
        linger_ms=20,
    )


def _normalize_kaggle_row(row: dict) -> dict:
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
    out = {}
    for k, v in row.items():
        out[rename.get(k, k)] = v
    return out


def _iter_dataset(path: str | None) -> Iterable[dict]:
    if path and Path(path).exists():
        print(f"[producer] streaming from {path}")
        for chunk in pd.read_csv(path, low_memory=False, chunksize=5000):
            chunk = chunk.dropna(subset=["Start_Lat", "Start_Lng", "Severity", "Start_Time"])
            for _, row in chunk.iterrows():
                yield _normalize_kaggle_row(row.to_dict())
    else:
        print("[producer] dataset not found — generating synthetic stream")
        # Endless synthetic stream
        while True:
            for ev in generate_events(5000, seed=None):
                yield ev


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> None:
    s = get_settings()
    rate_hz = float(os.getenv("STREAM_RATE_HZ", s.stream_rate_hz))
    mode = os.getenv("STREAM_REPLAY_MODE", s.stream_replay_mode)
    batch = int(os.getenv("STREAM_BATCH_SIZE", s.stream_batch_size))
    data_path = os.getenv("DATA_PATH", s.data_path)

    print(f"[producer] kafka={s.kafka_bootstrap_servers} topic={s.topic_crash_events}")
    print(f"[producer] mode={mode} rate_hz={rate_hz} batch={batch}")

    # Wait for Kafka to be reachable (cold-start can take 60-90s).
    producer = None
    for attempt in range(90):
        try:
            producer = _build_producer(s.kafka_bootstrap_servers)
            break
        except Exception as e:  # noqa: BLE001
            print(f"[producer] kafka not ready (attempt {attempt+1}/90: {e}); retrying in 2s", flush=True)
            time.sleep(2)
    if producer is None:
        raise RuntimeError("Could not connect to Kafka after 90 attempts")
    print(f"[producer] connected to Kafka; starting stream", flush=True)

    delay = 1.0 / max(rate_hz, 0.01)
    last_ts = None
    last_real = time.monotonic()
    burst_remaining = 0

    for i, ev in enumerate(_iter_dataset(data_path)):
        # Stamp a fresh ingest time so consumers see truly-live behavior
        ev["start_time"] = _now_iso()
        # Synthesize a stable id when missing
        ev.setdefault("source_id", f"STREAM-{i:09d}")

        producer.send(
            s.topic_crash_events,
            key=str(ev.get("source_id", i)),
            value=ev,
        )

        if (i + 1) % 50 == 0:
            print(f"[producer] sent {i + 1} events", flush=True)

        if mode == "realtime" and last_ts is not None:
            try:
                this_ts = pd.to_datetime(ev["start_time"], utc=True)
                gap = (this_ts - last_ts).total_seconds()
                gap = max(0.0, min(2.0, gap))  # clamp insane gaps
                time.sleep(gap)
            except Exception:
                time.sleep(delay)
        elif mode == "burst":
            if burst_remaining == 0 and random.random() < 0.05:
                burst_remaining = random.randint(8, 25)
            if burst_remaining > 0:
                burst_remaining -= 1
                time.sleep(delay * 0.2)
            else:
                time.sleep(delay * 1.6)
        else:
            time.sleep(delay)

        if mode == "realtime":
            try:
                last_ts = pd.to_datetime(ev["start_time"], utc=True)
            except Exception:
                last_ts = None

    producer.flush()
    producer.close()


if __name__ == "__main__":
    main()
