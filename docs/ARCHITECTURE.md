# CrashIntel Architecture

> Real-Time Geospatial Crash Risk Intelligence Platform

## 1. High-level dataflow

```
┌────────────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  US Accidents CSV /    │ →  │ Kafka producer   │ →  │ Kafka topic       │
│  Synthetic generator   │    │ (replay sim)     │    │ crash-events      │
└────────────────────────┘    └──────────────────┘    └────────┬─────────┘
                                                               ▼
                                                     ┌──────────────────┐
                                                     │  Kafka consumer  │
                                                     │  (asyncio loop)  │
                                                     └────────┬─────────┘
                                                              ▼
                          ┌────────────────────────────────────────────┐
                          │ ETL → H3 multi-res → ML risk inference      │
                          │ → PostGIS upsert → rolling-window refresh   │
                          └─────────────┬──────────────────────────────┘
                                        ▼
              ┌────────────────────────────────────────────────────┐
              │ FastAPI backend                                     │
              │  • REST  /api/{accidents,hotspots,analytics,ml}     │
              │  • WS    /api/streaming/ws  (fan-out)               │
              │  • SSE   /api/streaming/sse                         │
              └────────────────────────────┬───────────────────────┘
                                           ▼
              ┌────────────────────────────────────────────────────┐
              │ React + Mapbox + Deck.gl frontend                   │
              │  • GPU heatmap · H3 hex extrusions · cluster layer  │
              │  • Recharts severity / hourly / weather panels      │
              │  • Live feed, KPI strip, status bar                 │
              └────────────────────────────────────────────────────┘
```

## 2. Components

### Streaming layer
- **Producer** (`backend/app/streaming/producer.py`) — replays the historical
  US Accidents CSV at a configurable rate; supports `accelerated`, `realtime`,
  and `burst` modes. Falls back to a synthetic generator when the CSV is
  missing.
- **Consumer** (`backend/app/streaming/consumer.py`) — async loop that polls
  Kafka, runs each event through the shared ingestion pipeline, refreshes
  rolling-window metrics, and POSTs the enriched event to
  `/api/streaming/ingest` for WebSocket fan-out.
- **WS manager** (`backend/app/streaming/ws_manager.py`) — in-process
  pub/sub with a small ring buffer that hydrates new connections.
- **Sliding-window aggregator** (`backend/app/streaming/processor.py`) —
  exact in-memory window for fine-grained state-level metrics. The durable
  rolling 5/15/60-minute aggregates live in PostGIS for accuracy after
  service restarts.

### ML risk-prediction engine
- Pipeline: `OneHotEncoder` + scaling → `HistGradientBoostingClassifier`
  (default), with optional `XGBoost` and `RandomForest` baselines for
  comparison.
- Cyclical hour/day/month encodings + visibility/weather/junction features.
- Severity probabilities are fused with a deterministic weather penalty into
  a continuous `risk_score ∈ [0,1]` and bucketed into `low / med / high /
  extreme` bands.
- Falls back to a deterministic heuristic when no trained model artifact is
  present, so the platform is operational from first boot.

### Spatial layer
- **PostGIS** geography(Point, 4326) column with GiST index for radius +
  bbox queries (`ST_DWithin`, `ST_MakeEnvelope`).
- **Uber H3 (v4)** indexes at resolutions 7/8/9 for hexagonal aggregation.
  H3-r7 cells back the dashboard heatmap; r8/r9 are kept for drill-downs.
- **Hotspot upsert** keeps a rolling per-cell event count, avg/max severity,
  avg risk score, and last-event timestamp.

### Clustering
- **DBSCAN** with haversine metric (eps in km) for repeatable density-based
  hotspot grids — used by the dashboard's "Spatial Clusters" layer.
- **HDBSCAN** for variable-density hierarchical clustering — surfaces
  intersection-level micro-clusters that DBSCAN's fixed `eps` misses.

### API surface
| Endpoint | Purpose |
| --- | --- |
| `GET  /api/accidents`                | bbox query (severity, weather, hour filters) |
| `GET  /api/accidents/nearest`        | KNN within radius (PostGIS `ST_DWithin`) |
| `GET  /api/accidents/recent-stream`  | most recent streamed events |
| `GET  /api/hotspots/cells`           | H3 cells with risk score + boundary polygon |
| `GET  /api/hotspots/clusters`        | DBSCAN / HDBSCAN clusters |
| `GET  /api/analytics/kpi`            | dashboard KPI snapshot |
| `GET  /api/analytics/severity`       | severity histogram |
| `GET  /api/analytics/hourly`         | crashes by hour-of-day + avg severity |
| `GET  /api/analytics/weather`        | weather × severity bucketing |
| `GET  /api/analytics/dangerous-roads`| road-level risk ranking |
| `GET  /api/analytics/stream-windows` | rolling 5/15/60-minute aggregates |
| `GET  /api/ml/status`                | model load / metrics |
| `POST /api/ml/predict`               | risk inference for a single event |
| `WS   /api/streaming/ws`             | live event fan-out |
| `GET  /api/streaming/sse`            | SSE alternative |

### Frontend
- **React 18 + TypeScript + Vite** monolithic SPA.
- **Mapbox GL** dark-v11 base; falls back to Carto dark-matter when no
  Mapbox token is set, so the app is usable on first launch.
- **Deck.gl** `HeatmapLayer`, `PolygonLayer` (extruded H3 hexes),
  `ScatterplotLayer` (clusters + live event pulses).
- **Tanstack Query** for declarative server-state, **Zustand** for UI state.
- **Recharts** for severity / hourly / weather analytics panels.

## 3. Real-time architecture decisions

- **Why Kafka over a queue / direct WS?** Topics decouple the producer
  cadence from consumer scaling and let us add downstream consumers
  (analytics workers, alerting, archival) without touching the producer.
- **Why exact rolling windows in PostGIS instead of Spark Structured
  Streaming?** Live-tail data volume is small (only events tagged
  `is_streamed=true` within the window). A SQL aggregate query is simpler,
  exact, restart-safe, and removes a heavy operational dependency.
- **Why H3 in addition to PostGIS GiST?** PostGIS GiST is unbeatable for
  arbitrary geometric queries; H3 is unbeatable for fixed hexagonal
  aggregations the dashboard needs to render every frame. They complement
  each other.

## 4. Future integrations (modular by design)

- **HERE / TomTom / OSM** traffic feeds → new producer that emits to
  `crash-events` (or a sibling topic with the same Pydantic schema).
- **Weather APIs** (OpenWeather, NOAA) → `weather-events` topic, joined in
  the consumer for true weather-conditioned risk.
- **DOT / smart-city sensor feeds** → second producer; geocoded events
  feed into the same PostGIS schema.
- **Object storage archival** → consumer side-effect that writes Parquet
  partitions for long-term analytics.
