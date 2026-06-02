-- ============================================================
-- Real-Time Geospatial Crash Risk Intelligence Platform
-- Database initialization (PostgreSQL + PostGIS)
-- ============================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Core crash event table.
-- Columns mirror the US Accidents (Kaggle) schema with H3 + risk extensions.
CREATE TABLE IF NOT EXISTS accidents (
    id              BIGSERIAL PRIMARY KEY,
    source_id       TEXT UNIQUE,
    severity        SMALLINT NOT NULL CHECK (severity BETWEEN 1 AND 4),
    start_time      TIMESTAMPTZ NOT NULL,
    end_time        TIMESTAMPTZ,
    lat             DOUBLE PRECISION NOT NULL,
    lon             DOUBLE PRECISION NOT NULL,
    geom            GEOGRAPHY(Point, 4326) NOT NULL,

    -- Spatial index keys
    h3_r7           TEXT NOT NULL,
    h3_r8           TEXT NOT NULL,
    h3_r9           TEXT,

    -- Roadway / infra
    street          TEXT,
    city            TEXT,
    state           TEXT,
    country         TEXT DEFAULT 'US',
    timezone        TEXT,

    -- Weather / environment
    temperature_f   REAL,
    humidity_pct    REAL,
    visibility_mi   REAL,
    wind_speed_mph  REAL,
    precipitation_in REAL,
    weather_condition TEXT,
    pressure_in     REAL,

    -- Roadway features
    traffic_signal  BOOLEAN DEFAULT FALSE,
    junction        BOOLEAN DEFAULT FALSE,
    crossing        BOOLEAN DEFAULT FALSE,
    stop            BOOLEAN DEFAULT FALSE,
    roundabout      BOOLEAN DEFAULT FALSE,
    railway         BOOLEAN DEFAULT FALSE,

    -- Day/night
    sunrise_sunset  TEXT,            -- 'Day' | 'Night'

    -- Risk scores from ML pipeline
    predicted_severity SMALLINT,
    risk_score      REAL,            -- 0.0 .. 1.0
    risk_band       TEXT,            -- 'low'|'med'|'high'|'extreme'

    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_streamed     BOOLEAN DEFAULT FALSE
);

-- Spatial index (GiST on geography)
CREATE INDEX IF NOT EXISTS idx_accidents_geom_gist ON accidents USING GIST (geom);

-- Temporal indexes
CREATE INDEX IF NOT EXISTS idx_accidents_start_time ON accidents (start_time DESC);
CREATE INDEX IF NOT EXISTS idx_accidents_ingested_at ON accidents (ingested_at DESC);

-- H3 indexes for hexagonal aggregation
CREATE INDEX IF NOT EXISTS idx_accidents_h3_r7 ON accidents (h3_r7);
CREATE INDEX IF NOT EXISTS idx_accidents_h3_r8 ON accidents (h3_r8);

-- Common filter combos
CREATE INDEX IF NOT EXISTS idx_accidents_state_severity ON accidents (state, severity);
CREATE INDEX IF NOT EXISTS idx_accidents_weather ON accidents (weather_condition);

-- ------------------------------------------------------------
-- Materialized rolling hotspot view (5-minute window)
-- Refreshed by the streaming consumer.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hotspot_cells (
    h3_index    TEXT PRIMARY KEY,
    resolution  SMALLINT NOT NULL,
    centroid    GEOGRAPHY(Point, 4326) NOT NULL,
    event_count INTEGER NOT NULL DEFAULT 0,
    avg_severity REAL NOT NULL DEFAULT 0,
    max_severity SMALLINT NOT NULL DEFAULT 0,
    risk_score  REAL NOT NULL DEFAULT 0,
    last_event_at TIMESTAMPTZ,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_hotspot_cells_centroid ON hotspot_cells USING GIST (centroid);
CREATE INDEX IF NOT EXISTS idx_hotspot_cells_risk ON hotspot_cells (risk_score DESC);

-- ------------------------------------------------------------
-- Stream window aggregates (rolling 5/15/60 min)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stream_window_metrics (
    window_label TEXT PRIMARY KEY,    -- '5m', '15m', '60m'
    window_seconds INTEGER NOT NULL,
    event_count INTEGER NOT NULL DEFAULT 0,
    high_severity_count INTEGER NOT NULL DEFAULT 0,
    avg_risk_score REAL NOT NULL DEFAULT 0,
    last_updated TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO stream_window_metrics (window_label, window_seconds)
VALUES ('5m', 300), ('15m', 900), ('60m', 3600)
ON CONFLICT DO NOTHING;
