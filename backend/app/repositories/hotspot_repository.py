from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class HotspotRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def upsert_cell(
        self,
        h3_index: str,
        resolution: int,
        lat: float,
        lon: float,
        severity: int,
        risk_score: float,
        event_time,
    ) -> None:
        # NOTE: avg_severity is REAL and max_severity is SMALLINT — bind the
        # severity value through *two* parameters with explicit casts, otherwise
        # asyncpg raises AmbiguousParameterError ("real versus smallint") when
        # the same bind shows up in mixed-type columns.
        sql = text(
            """
            INSERT INTO hotspot_cells
                (h3_index, resolution, centroid, event_count,
                 avg_severity, max_severity, risk_score, last_event_at, updated_at)
            VALUES
                (:h3_index, :resolution,
                 ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                 1,
                 CAST(:avg_sev AS real),
                 CAST(:max_sev AS smallint),
                 CAST(:risk_score AS real),
                 :event_time,
                 NOW())
            ON CONFLICT (h3_index) DO UPDATE SET
                event_count   = hotspot_cells.event_count + 1,
                avg_severity  = ((hotspot_cells.avg_severity * hotspot_cells.event_count) + EXCLUDED.avg_severity)
                                / (hotspot_cells.event_count + 1),
                max_severity  = GREATEST(hotspot_cells.max_severity, EXCLUDED.max_severity),
                risk_score    = ((hotspot_cells.risk_score * hotspot_cells.event_count) + EXCLUDED.risk_score)
                                / (hotspot_cells.event_count + 1),
                last_event_at = GREATEST(COALESCE(hotspot_cells.last_event_at, EXCLUDED.last_event_at),
                                         EXCLUDED.last_event_at),
                updated_at    = NOW()
            """
        )
        await self.s.execute(
            sql,
            dict(
                h3_index=h3_index,
                resolution=resolution,
                lat=lat,
                lon=lon,
                avg_sev=float(severity),
                max_sev=int(severity),
                risk_score=float(risk_score),
                event_time=event_time,
            ),
        )

    async def top_cells(self, limit: int = 200) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT h3_index, resolution,
                   ST_Y(centroid::geometry) AS lat,
                   ST_X(centroid::geometry) AS lon,
                   event_count, avg_severity, max_severity, risk_score, last_event_at
            FROM hotspot_cells
            ORDER BY risk_score DESC, event_count DESC
            LIMIT :limit
            """
        )
        result = await self.s.execute(sql, {"limit": limit})
        return [dict(r._mapping) for r in result.all()]

    async def cells_in_bbox(
        self, min_lon: float, min_lat: float, max_lon: float, max_lat: float, limit: int = 1000
    ) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT h3_index, resolution,
                   ST_Y(centroid::geometry) AS lat,
                   ST_X(centroid::geometry) AS lon,
                   event_count, avg_severity, max_severity, risk_score, last_event_at
            FROM hotspot_cells
            WHERE centroid && ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)::geography
            ORDER BY risk_score DESC
            LIMIT :limit
            """
        )
        result = await self.s.execute(
            sql,
            dict(min_lon=min_lon, min_lat=min_lat, max_lon=max_lon, max_lat=max_lat, limit=limit),
        )
        return [dict(r._mapping) for r in result.all()]
