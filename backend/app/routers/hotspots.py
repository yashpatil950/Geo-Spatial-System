from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import db_session
from ..repositories.hotspot_repository import HotspotRepository
from ..services.h3_service import H3Service
from ..services.clustering_service import ClusteringService
from ..repositories.accident_repository import AccidentRepository

router = APIRouter(prefix="/api/hotspots", tags=["hotspots"])

_settings = get_settings()
_h3 = H3Service(default_resolution=_settings.h3_resolution)
_cluster = ClusteringService()


@router.get("/cells")
async def hotspot_cells(
    min_lon: float | None = None,
    min_lat: float | None = None,
    max_lon: float | None = None,
    max_lat: float | None = None,
    limit: int = Query(500, le=5000),
    s: AsyncSession = Depends(db_session),
):
    repo = HotspotRepository(s)
    if None not in (min_lon, min_lat, max_lon, max_lat):
        rows = await repo.cells_in_bbox(min_lon, min_lat, max_lon, max_lat, limit=limit)
    else:
        rows = await repo.top_cells(limit=limit)

    # Attach H3 boundary GeoJSON for hex polygons.
    for r in rows:
        r["boundary"] = _h3.boundary_geojson(r["h3_index"])
    return rows


@router.get("/clusters")
async def clusters(
    algo: str = Query("dbscan", pattern="^(dbscan|hdbscan)$"),
    eps_km: float = Query(0.4, ge=0.05, le=10.0),
    min_samples: int = Query(5, ge=2, le=100),
    since_minutes: int = Query(60 * 24 * 7, ge=15, le=60 * 24 * 60),
    s: AsyncSession = Depends(db_session),
):
    rows = await AccidentRepository(s).cluster_points(
        since_minutes=since_minutes, limit=8000
    )
    points = [(r["lat"], r["lon"], r["severity"]) for r in rows]
    if algo == "hdbscan":
        clusters = _cluster.hdbscan(points, min_cluster_size=max(min_samples, 5))
    else:
        clusters = _cluster.dbscan(points, eps_km=eps_km, min_samples=min_samples)
    return {
        "algo": algo,
        "params": {"eps_km": eps_km, "min_samples": min_samples, "since_minutes": since_minutes},
        "input_points": len(points),
        "clusters": [c.__dict__ for c in clusters],
    }
