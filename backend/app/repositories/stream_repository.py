from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


WINDOWS = {"5m": 300, "15m": 900, "60m": 3600}


class StreamRepository:
    """Rolling-window aggregates over recently-streamed events.

    Each tick recomputes counts/avg-risk for the {5m, 15m, 60m} windows by
    scanning events with `is_streamed=true AND ingested_at >= now() - window`.
    The data volume is tiny (only the live tail), so this is cheap and exact.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def refresh_windows(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for label, seconds in WINDOWS.items():
            cutoff = datetime.utcnow() - timedelta(seconds=seconds)
            sql = text(
                """
                SELECT COUNT(*)::int                                     AS event_count,
                       COUNT(*) FILTER (WHERE severity >= 3)::int        AS high_severity_count,
                       COALESCE(AVG(risk_score), 0)::float               AS avg_risk_score
                FROM accidents
                WHERE is_streamed = TRUE AND ingested_at >= :cutoff
                """
            )
            row = (await self.s.execute(sql, {"cutoff": cutoff})).first()
            metrics = dict(row._mapping) if row else {}
            metrics.update(window_label=label, window_seconds=seconds)

            upd = text(
                """
                UPDATE stream_window_metrics
                SET event_count = :event_count,
                    high_severity_count = :high_severity_count,
                    avg_risk_score = :avg_risk_score,
                    last_updated = NOW()
                WHERE window_label = :window_label
                """
            )
            await self.s.execute(upd, metrics)
            out[label] = metrics
        return out

    async def get_all(self) -> list[dict[str, Any]]:
        sql = text(
            """
            SELECT window_label, window_seconds, event_count,
                   high_severity_count, avg_risk_score, last_updated
            FROM stream_window_metrics
            ORDER BY window_seconds
            """
        )
        return [dict(r._mapping) for r in (await self.s.execute(sql)).all()]
