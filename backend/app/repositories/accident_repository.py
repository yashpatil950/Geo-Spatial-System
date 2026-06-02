from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class AccidentRepository:
    """Async repository for crash events.

    All spatial filtering goes through PostGIS (ST_DWithin / ST_Intersects /
    ST_MakeEnvelope) so queries leverage the GiST index on `accidents.geom`.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def insert(self, payload: dict[str, Any]) -> int:
        sql = text(
            """
            INSERT INTO accidents (
                source_id, severity, start_time, end_time, lat, lon, geom,
                h3_r7, h3_r8, h3_r9,
                street, city, state, country, timezone,
                temperature_f, humidity_pct, visibility_mi, wind_speed_mph,
                precipitation_in, weather_condition, pressure_in,
                traffic_signal, junction, crossing, stop, roundabout, railway,
                sunrise_sunset,
                predicted_severity, risk_score, risk_band, is_streamed
            ) VALUES (
                :source_id, :severity, :start_time, :end_time, :lat, :lon,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :h3_r7, :h3_r8, :h3_r9,
                :street, :city, :state, :country, :timezone,
                :temperature_f, :humidity_pct, :visibility_mi, :wind_speed_mph,
                :precipitation_in, :weather_condition, :pressure_in,
                :traffic_signal, :junction, :crossing, :stop, :roundabout, :railway,
                :sunrise_sunset,
                :predicted_severity, :risk_score, :risk_band, :is_streamed
            )
            ON CONFLICT (source_id) DO UPDATE SET
                predicted_severity = EXCLUDED.predicted_severity,
                risk_score         = EXCLUDED.risk_score,
                risk_band          = EXCLUDED.risk_band,
                is_streamed        = EXCLUDED.is_streamed
            RETURNING id
            """
        )
        result = await self.s.execute(sql, payload)
        row = result.first()
        return int(row[0]) if row else 0

    async def list_in_bbox(
        self,
        min_lon: float,
        min_lat: float,
        max_lon: float,
        max_lat: float,
        severity_min: int = 1,
        severity_max: int = 4,
        weather: Optional[str] = None,
        hour_start: Optional[int] = None,
        hour_end: Optional[int] = None,
        limit: int = 5000,
    ) -> list[dict[str, Any]]:
        clauses = ["geom && ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)::geography"]
        clauses.append("severity BETWEEN :smin AND :smax")
        params: dict[str, Any] = {
            "min_lon": min_lon, "min_lat": min_lat,
            "max_lon": max_lon, "max_lat": max_lat,
            "smin": severity_min, "smax": severity_max,
            "limit": limit,
        }
        if weather:
            clauses.append("weather_condition ILIKE :weather")
            params["weather"] = f"%{weather}%"
        if hour_start is not None and hour_end is not None:
            clauses.append("EXTRACT(HOUR FROM start_time) BETWEEN :hs AND :he")
            params["hs"] = hour_start
            params["he"] = hour_end

        sql = text(
            f"""
            SELECT id, source_id, severity, start_time, lat, lon, h3_r7, h3_r8,
                   city, state, weather_condition, temperature_f, visibility_mi,
                   sunrise_sunset, predicted_severity, risk_score, risk_band, is_streamed
            FROM accidents
            WHERE {" AND ".join(clauses)}
            ORDER BY start_time DESC
            LIMIT :limit
            """
        )
        result = await self.s.execute(sql, params)
        return [dict(r._mapping) for r in result.all()]

    async def nearest(self, lat: float, lon: float, radius_m: float, limit: int = 50):
        sql = text(
            """
            SELECT id, source_id, severity, start_time, lat, lon, h3_r7,
                   city, state, weather_condition, risk_score, risk_band,
                   ST_Distance(geom, ST_MakePoint(:lon, :lat)::geography) AS distance_m
            FROM accidents
            WHERE ST_DWithin(geom, ST_MakePoint(:lon, :lat)::geography, :radius)
            ORDER BY distance_m ASC
            LIMIT :limit
            """
        )
        result = await self.s.execute(
            sql, {"lon": lon, "lat": lat, "radius": radius_m, "limit": limit}
        )
        return [dict(r._mapping) for r in result.all()]

    async def severity_histogram(self) -> list[dict[str, Any]]:
        sql = text(
            "SELECT severity, COUNT(*)::int AS count FROM accidents GROUP BY severity ORDER BY severity"
        )
        return [dict(r._mapping) for r in (await self.s.execute(sql)).all()]

    async def hourly_distribution(self) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT EXTRACT(HOUR FROM start_time)::int AS hour,
                   COUNT(*)::int AS count,
                   AVG(severity)::float AS avg_severity
            FROM accidents
            GROUP BY hour
            ORDER BY hour
            """
        )
        return [dict(r._mapping) for r in (await self.s.execute(sql)).all()]

    async def weather_distribution(self) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT COALESCE(weather_condition, 'Unknown') AS weather_condition,
                   COUNT(*)::int AS count,
                   AVG(severity)::float AS avg_severity
            FROM accidents
            GROUP BY weather_condition
            ORDER BY count DESC
            LIMIT 20
            """
        )
        return [dict(r._mapping) for r in (await self.s.execute(sql)).all()]

    async def dangerous_roads(self, limit: int = 25) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT street, MIN(city) AS city, MIN(state) AS state,
                   COUNT(*)::int AS event_count,
                   AVG(severity)::float AS avg_severity,
                   AVG(COALESCE(risk_score, severity / 4.0))::float AS risk_score
            FROM accidents
            WHERE street IS NOT NULL AND street <> ''
            GROUP BY street
            HAVING COUNT(*) >= 3
            ORDER BY risk_score DESC, event_count DESC
            LIMIT :limit
            """
        )
        result = await self.s.execute(sql, {"limit": limit})
        return [dict(r._mapping) for r in result.all()]

    async def kpi_snapshot(self) -> dict[str, Any]:
        sql = text(
            """
            SELECT
                COUNT(*)::int                                       AS total_events,
                COUNT(*) FILTER (WHERE severity >= 3)::int          AS high_severity_events,
                COUNT(DISTINCT state)::int                          AS distinct_states,
                COUNT(DISTINCT city)::int                           AS distinct_cities,
                COALESCE(AVG(severity), 0)::float                   AS avg_severity,
                MAX(start_time)                                     AS last_event_at
            FROM accidents
            """
        )
        row = (await self.s.execute(sql)).first()
        return dict(row._mapping) if row else {}

    async def recent_streamed(self, limit: int = 50) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT id, source_id, severity, start_time, lat, lon, h3_r7,
                   city, state, weather_condition, risk_score, risk_band
            FROM accidents
            WHERE is_streamed = TRUE
            ORDER BY ingested_at DESC
            LIMIT :limit
            """
        )
        result = await self.s.execute(sql, {"limit": limit})
        return [dict(r._mapping) for r in result.all()]

    async def cluster_points(
        self, since_minutes: int = 60 * 24, limit: int = 5000
    ) -> list[dict[str, Any]]:
        cutoff = datetime.utcnow() - timedelta(minutes=since_minutes)
        sql = text(
            """
            SELECT id, lat, lon, severity
            FROM accidents
            WHERE start_time >= :cutoff
            LIMIT :limit
            """
        )
        result = await self.s.execute(sql, {"cutoff": cutoff, "limit": limit})
        return [dict(r._mapping) for r in result.all()]
