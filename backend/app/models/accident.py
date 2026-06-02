from datetime import datetime
from typing import Optional

from geoalchemy2 import Geography
from sqlalchemy import Boolean, DateTime, Integer, Float, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Accident(Base):
    __tablename__ = "accidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[Optional[str]] = mapped_column(Text, unique=True)

    severity: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[object] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )

    h3_r7: Mapped[str] = mapped_column(Text, nullable=False)
    h3_r8: Mapped[str] = mapped_column(Text, nullable=False)
    h3_r9: Mapped[Optional[str]] = mapped_column(Text)

    street: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(Text)
    state: Mapped[Optional[str]] = mapped_column(Text)
    country: Mapped[Optional[str]] = mapped_column(Text, default="US")
    timezone: Mapped[Optional[str]] = mapped_column(Text)

    temperature_f: Mapped[Optional[float]] = mapped_column(Float)
    humidity_pct: Mapped[Optional[float]] = mapped_column(Float)
    visibility_mi: Mapped[Optional[float]] = mapped_column(Float)
    wind_speed_mph: Mapped[Optional[float]] = mapped_column(Float)
    precipitation_in: Mapped[Optional[float]] = mapped_column(Float)
    weather_condition: Mapped[Optional[str]] = mapped_column(Text)
    pressure_in: Mapped[Optional[float]] = mapped_column(Float)

    traffic_signal: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    junction: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    crossing: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    stop: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    roundabout: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
    railway: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)

    sunrise_sunset: Mapped[Optional[str]] = mapped_column(String(8))

    predicted_severity: Mapped[Optional[int]] = mapped_column(SmallInteger)
    risk_score: Mapped[Optional[float]] = mapped_column(Float)
    risk_band: Mapped[Optional[str]] = mapped_column(String(16))

    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="NOW()"
    )
    is_streamed: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)


class HotspotCell(Base):
    __tablename__ = "hotspot_cells"

    h3_index: Mapped[str] = mapped_column(Text, primary_key=True)
    resolution: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    centroid: Mapped[object] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    event_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_severity: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    max_severity: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    last_event_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="NOW()"
    )


class StreamWindowMetric(Base):
    __tablename__ = "stream_window_metrics"

    window_label: Mapped[str] = mapped_column(Text, primary_key=True)
    window_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    event_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_severity_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_risk_score: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="NOW()"
    )
