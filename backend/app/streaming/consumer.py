"""Kafka consumer service.

Pulls crash events from `crash-events`, enriches them with H3 + ML risk score
via the shared ingestion pipeline, persists to PostGIS, refreshes rolling
window aggregates, and POSTs the enriched event to the FastAPI backend's
internal ingestion endpoint so it can fan it out over WebSockets.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any

import httpx
from kafka import KafkaConsumer

from app.config import get_settings
from app.database import get_async_session
from app.etl.ingest import ingest_event
from app.repositories.stream_repository import StreamRepository


_settings = get_settings()


def _build_consumer() -> KafkaConsumer:
    return KafkaConsumer(
        _settings.topic_crash_events,
        bootstrap_servers=_settings.kafka_bootstrap_servers,
        group_id="crashintel-consumer",
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
        auto_offset_reset="latest",
        enable_auto_commit=True,
        max_poll_records=64,
        session_timeout_ms=30_000,
    )


async def _process_event(ev: dict[str, Any], client: httpx.AsyncClient) -> None:
    # Persist + enrich
    async with get_async_session() as s:
        enriched = await ingest_event(s, ev, is_streamed=True)
        await StreamRepository(s).refresh_windows()

    # Notify backend so it can fan-out via WebSocket. We pass a slim payload.
    payload = {
        "id": enriched.get("id"),
        "source_id": enriched.get("source_id"),
        "severity": enriched.get("severity"),
        "start_time": enriched.get("start_time").isoformat()
        if hasattr(enriched.get("start_time"), "isoformat")
        else enriched.get("start_time"),
        "lat": enriched.get("lat"),
        "lon": enriched.get("lon"),
        "city": enriched.get("city"),
        "state": enriched.get("state"),
        "weather_condition": enriched.get("weather_condition"),
        "risk_score": enriched.get("risk_score"),
        "risk_band": enriched.get("risk_band"),
        "h3_r7": enriched.get("h3_r7"),
    }

    url = os.getenv("BACKEND_INGEST_URL", _settings.backend_ingest_url)
    try:
        await client.post(url, json=payload, timeout=2.5)
    except Exception:
        # Backend fanout is best-effort; persistence already happened.
        pass


async def _run_async() -> None:
    consumer = None
    for attempt in range(90):
        try:
            consumer = _build_consumer()
            break
        except Exception as e:  # noqa: BLE001
            print(f"[consumer] kafka not ready (attempt {attempt+1}/90: {e}); retrying in 2s", flush=True)
            time.sleep(2)
    if consumer is None:
        raise RuntimeError("Could not connect to Kafka after 90 attempts")

    print(f"[consumer] subscribed to {_settings.topic_crash_events}", flush=True)
    async with httpx.AsyncClient() as client:
        loop = asyncio.get_running_loop()
        while True:
            # poll() is synchronous; run it in a thread so the event loop stays free.
            batch = await loop.run_in_executor(None, lambda: consumer.poll(timeout_ms=500, max_records=64))
            if not batch:
                continue
            processed = 0
            for tp, records in batch.items():
                for r in records:
                    try:
                        await _process_event(r.value, client)
                        processed += 1
                    except Exception as e:  # noqa: BLE001
                        print(f"[consumer] error processing event: {e}", flush=True)
            if processed:
                print(f"[consumer] processed {processed} events", flush=True)


def main() -> None:
    asyncio.run(_run_async())


if __name__ == "__main__":
    main()
