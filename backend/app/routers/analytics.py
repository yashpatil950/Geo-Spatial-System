from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..repositories.accident_repository import AccidentRepository
from ..repositories.stream_repository import StreamRepository

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/severity")
async def severity_distribution(s: AsyncSession = Depends(db_session)):
    return await AccidentRepository(s).severity_histogram()


@router.get("/hourly")
async def hourly_distribution(s: AsyncSession = Depends(db_session)):
    return await AccidentRepository(s).hourly_distribution()


@router.get("/weather")
async def weather_distribution(s: AsyncSession = Depends(db_session)):
    return await AccidentRepository(s).weather_distribution()


@router.get("/dangerous-roads")
async def dangerous_roads(
    limit: int = Query(25, le=200),
    s: AsyncSession = Depends(db_session),
):
    return await AccidentRepository(s).dangerous_roads(limit=limit)


@router.get("/kpi")
async def kpi(s: AsyncSession = Depends(db_session)):
    accidents_repo = AccidentRepository(s)
    stream_repo = StreamRepository(s)

    base = await accidents_repo.kpi_snapshot()
    windows = {w["window_label"]: w for w in await stream_repo.get_all()}

    return {
        "total_events": int(base.get("total_events") or 0),
        "high_severity_events": int(base.get("high_severity_events") or 0),
        "distinct_states": int(base.get("distinct_states") or 0),
        "distinct_cities": int(base.get("distinct_cities") or 0),
        "avg_severity": float(base.get("avg_severity") or 0.0),
        "last_event_at": base.get("last_event_at"),
        "streaming_events_5m": int(windows.get("5m", {}).get("event_count") or 0),
        "streaming_events_15m": int(windows.get("15m", {}).get("event_count") or 0),
        "streaming_events_60m": int(windows.get("60m", {}).get("event_count") or 0),
        "avg_risk_score_5m": float(windows.get("5m", {}).get("avg_risk_score") or 0.0),
    }


@router.get("/stream-windows")
async def stream_windows(s: AsyncSession = Depends(db_session)):
    repo = StreamRepository(s)
    await repo.refresh_windows()
    return await repo.get_all()
