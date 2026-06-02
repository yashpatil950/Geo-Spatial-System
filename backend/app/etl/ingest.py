"""Bulk ingestion of crash records into PostGIS.

Used both by the streaming consumer (single-row upserts) and by the seed
script (bulk historical load). Handles H3 indexing + risk inference per row.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..ml.inference import RiskModel
from ..repositories.accident_repository import AccidentRepository
from ..repositories.hotspot_repository import HotspotRepository
from ..services.h3_service import H3Service


_settings = get_settings()
_h3 = H3Service(default_resolution=_settings.h3_resolution)
_risk_model = RiskModel(_settings.ml_model_path, _settings.ml_feature_schema_path)


def _normalize_event(ev: dict[str, Any], is_streamed: bool) -> dict[str, Any]:
    lat, lon = float(ev["lat"]), float(ev["lon"])
    h3 = _h3.index_multi(lat, lon)

    start_time = ev.get("start_time")
    if isinstance(start_time, str):
        start_time = datetime.fromisoformat(start_time.replace("Z", "+00:00"))

    end_time = ev.get("end_time")
    if isinstance(end_time, str):
        end_time = datetime.fromisoformat(end_time.replace("Z", "+00:00"))

    risk = _risk_model.predict({**ev, "start_time": ev.get("start_time")})

    return {
        "source_id": ev.get("source_id"),
        "severity": int(ev.get("severity") or 2),
        "start_time": start_time,
        "end_time": end_time,
        "lat": lat,
        "lon": lon,
        "h3_r7": h3["h3_r7"],
        "h3_r8": h3["h3_r8"],
        "h3_r9": h3["h3_r9"],
        "street": ev.get("street"),
        "city": ev.get("city"),
        "state": ev.get("state"),
        "country": ev.get("country", "US"),
        "timezone": ev.get("timezone"),
        "temperature_f": ev.get("temperature_f"),
        "humidity_pct": ev.get("humidity_pct"),
        "visibility_mi": ev.get("visibility_mi"),
        "wind_speed_mph": ev.get("wind_speed_mph"),
        "precipitation_in": ev.get("precipitation_in"),
        "weather_condition": ev.get("weather_condition"),
        "pressure_in": ev.get("pressure_in"),
        "traffic_signal": bool(ev.get("traffic_signal", False)),
        "junction": bool(ev.get("junction", False)),
        "crossing": bool(ev.get("crossing", False)),
        "stop": bool(ev.get("stop", False)),
        "roundabout": bool(ev.get("roundabout", False)),
        "railway": bool(ev.get("railway", False)),
        "sunrise_sunset": ev.get("sunrise_sunset"),
        "predicted_severity": risk["predicted_severity"],
        "risk_score": risk["risk_score"],
        "risk_band": risk["risk_band"],
        "is_streamed": is_streamed,
    }


async def ingest_event(session: AsyncSession, ev: dict[str, Any], is_streamed: bool = False) -> dict[str, Any]:
    payload = _normalize_event(ev, is_streamed=is_streamed)
    accidents = AccidentRepository(session)
    hotspots = HotspotRepository(session)

    new_id = await accidents.insert(payload)

    centroid_lat, centroid_lon = _h3.centroid(payload["h3_r7"])
    await hotspots.upsert_cell(
        h3_index=payload["h3_r7"],
        resolution=7,
        lat=centroid_lat,
        lon=centroid_lon,
        severity=payload["severity"],
        risk_score=payload["risk_score"] or 0.0,
        event_time=payload["start_time"],
    )
    return {**payload, "id": new_id}


async def ingest_csv(
    session: AsyncSession, events: Iterable[dict[str, Any]], is_streamed: bool = False
) -> int:
    count = 0
    for ev in events:
        await ingest_event(session, ev, is_streamed=is_streamed)
        count += 1
    return count
