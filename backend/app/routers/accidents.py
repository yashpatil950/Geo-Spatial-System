from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..repositories.accident_repository import AccidentRepository
from ..schemas.accident import AccidentOut

router = APIRouter(prefix="/api/accidents", tags=["accidents"])


@router.get("", response_model=list[AccidentOut])
async def list_in_bbox(
    min_lon: float = Query(...),
    min_lat: float = Query(...),
    max_lon: float = Query(...),
    max_lat: float = Query(...),
    severity_min: int = Query(1, ge=1, le=4),
    severity_max: int = Query(4, ge=1, le=4),
    weather: Optional[str] = None,
    hour_start: Optional[int] = Query(None, ge=0, le=23),
    hour_end: Optional[int] = Query(None, ge=0, le=23),
    limit: int = Query(5000, le=20_000),
    s: AsyncSession = Depends(db_session),
):
    rows = await AccidentRepository(s).list_in_bbox(
        min_lon=min_lon, min_lat=min_lat,
        max_lon=max_lon, max_lat=max_lat,
        severity_min=severity_min, severity_max=severity_max,
        weather=weather, hour_start=hour_start, hour_end=hour_end,
        limit=limit,
    )
    return rows


@router.get("/nearest")
async def nearest(
    lat: float,
    lon: float,
    radius_m: float = Query(2000, ge=1, le=50_000),
    limit: int = Query(50, le=500),
    s: AsyncSession = Depends(db_session),
):
    return await AccidentRepository(s).nearest(lat=lat, lon=lon, radius_m=radius_m, limit=limit)


@router.get("/recent-stream", response_model=list[AccidentOut])
async def recent_stream(
    limit: int = Query(50, le=500),
    s: AsyncSession = Depends(db_session),
):
    return await AccidentRepository(s).recent_streamed(limit=limit)
