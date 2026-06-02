# CrashIntel — Real-Time Geospatial Crash Risk Intelligence Platform

A research-style, production-shaped, end-to-end geospatial transportation
analytics platform. CrashIntel ingests historical crash datasets, replays
them as a **simulated real-time event stream** through Kafka, enriches
events with **H3 spatial indexing + ML risk prediction**, persists into
**PostGIS**, and renders a **transportation operations command-center
dashboard** with **Deck.gl + Mapbox** for live geospatial visual analytics.

> This project was inspired by modern transportation safety analytics and
> geospatial visual analytics research — including work on real-time crash
> risk prediction, network-based crash-risk assessment, dynamic accident
> hotspot analytics (CARTO-style), and graph-based traffic accident
> prediction (TAP) repositories. Concepts are adapted, not copied; the
> implementation is original.

---

## ✦ What it does

| Capability                         | How |
| ---------------------------------- | --- |
| Detect geospatial crash hotspots   | H3 multi-resolution aggregation + PostGIS GiST |
| Predict crash severity / risk      | HistGradientBoosting (default) / XGBoost / RandomForest |
| Spatiotemporal analytics           | hour-of-day, weather × severity, rolling 5/15/60-min windows |
| Stream simulated crash events      | Kafka producer replay (accelerated / realtime / burst modes) |
| Real-time dashboard updates        | WebSocket fan-out + SSE fallback |
| Live risk heatmaps + clusters      | Deck.gl GPU heatmap, extruded H3 hexes, DBSCAN / HDBSCAN |
| Dangerous-road ranking             | road-level risk-weighted aggregation |
| Future API integration             | producer/consumer architecture is feed-agnostic |

---

## ✦ Architecture

```
US Accidents CSV ──▶ Kafka producer ──▶ crash-events topic ──▶ Kafka consumer
                                                               │
                                                               ▼
                            H3 indexing + ML risk inference + PostGIS upsert
                                                               │
                                                               ▼
                       FastAPI (REST + WebSocket / SSE) ◀── rolling windows
                                                               │
                                                               ▼
                React + Mapbox + Deck.gl visual analytics dashboard
```

Detailed docs in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

### Stack

- **Backend** — Python 3.11, FastAPI, SQLAlchemy 2 (async), GeoAlchemy2,
  GeoPandas, Shapely, kafka-python, scikit-learn, XGBoost, HDBSCAN, Uber H3.
- **Database** — PostgreSQL 16 + PostGIS 3.4 (GiST + H3 indexed).
- **Streaming** — Apache Kafka (Confluent images), in-process WS manager.
- **Frontend** — React 18, TypeScript, Vite, Tailwind, Mapbox GL, Deck.gl,
  Tanstack Query, Zustand, Recharts.
- **Infra** — docker-compose orchestrates 6 services (postgis, zookeeper,
  kafka, backend, consumer, producer, frontend).

---

## ✦ Quick start

```bash
# 0. Clone + env
cp .env.example .env
# (Optional) export VITE_MAPBOX_TOKEN=pk.your_public_token  → 3D dark Mapbox base
#   Without a token, the app uses a free Carto dark-matter basemap.

# 1. Bring up the full stack
docker compose up --build

# 2. Open the dashboard
open http://localhost:5173

# 3. Seed historical events (synthetic, no download required)
docker compose exec backend python scripts/seed_data.py --rows 30000

# 4. (Optional) Train the ML model (synthetic-fallback if no CSV present)
docker compose exec backend python -m app.ml.train --algo hgb --rows 80000
docker compose restart backend consumer
```

After step 3 you'll see ~30k historical crash events appear on the heatmap;
the producer container is already replaying simulated live events into
Kafka, so the **Live Crash Stream** panel + the streaming KPIs in the
header should start updating within a few seconds.

### Real Kaggle dataset

Drop the CSV at `data/raw/us_accidents.csv` (see
[`data/README.md`](data/README.md)) and the producer / training pipeline
will pick it up automatically. No download is required to run the
platform — the synthetic generator covers the demo path.

---

## ✦ Streaming architecture (read this if nothing else)

CrashIntel demonstrates **Kafka-based simulated live crash event
streaming** generated from historical transportation safety datasets. The
architecture is intentionally modular so that future integration with
**real-time DOT traffic feeds, roadway sensors, weather APIs, and smart
city transportation infrastructure** is a producer-side concern only —
nothing else in the platform changes.

Three replay modes (env: `STREAM_REPLAY_MODE`):

| Mode          | Behaviour                                                |
| ------------- | -------------------------------------------------------- |
| `accelerated` | constant rate from `STREAM_RATE_HZ` (default for demos)  |
| `realtime`    | pause equal to inter-arrival time of source timestamps   |
| `burst`       | random short bursts to simulate roadway incident clusters|

Consumer responsibilities:

1. Pull from `crash-events`.
2. Enrich each event with H3 indexes (r7/r8/r9), ML risk score, risk band.
3. Upsert into the spatial tables (`accidents`, `hotspot_cells`).
4. Refresh rolling-window metrics (`stream_window_metrics`).
5. POST the enriched payload to FastAPI's `/api/streaming/ingest`, which
   fans the event out over WebSockets to all connected dashboards.

---

## ✦ ML pipeline

```bash
docker compose exec backend python -m app.ml.train --algo hgb --rows 200000
```

Algorithms (selectable via `--algo`):

- `hgb`  — `HistGradientBoostingClassifier` (default; best speed / quality)
- `xgb`  — `XGBoostClassifier` (`tree_method="hist"`, multi-softprob)
- `rf`   — `RandomForestClassifier` (baseline / comparison)

Reports macro-F1, macro AUC (one-vs-rest), confusion matrix, and saves
both the model artifact and a JSON feature schema. Inference time produces
`predicted_severity`, `risk_score ∈ [0,1]`, and a `risk_band` (`low / med
/ high / extreme`).

If no artifact is on disk, the `RiskModel` falls back to a deterministic
weather-aware heuristic so the streaming pipeline keeps working from the
moment you start the stack.

---

## ✦ Spatial intelligence

- **PostGIS** — GiST-indexed `geography(Point, 4326)`, `ST_DWithin`,
  `ST_MakeEnvelope`, `ST_Distance`.
- **H3** — multi-resolution (`r7/r8/r9`) hexagonal indexing; the dashboard
  H3 layer renders r7 cells with risk-band colouring and event-count
  extrusion via `PolygonLayer`.
- **DBSCAN** (haversine, fixed `eps` km) — repeatable density grids.
- **HDBSCAN** — variable-density, intersection-level clusters.
- **Spatiotemporal filters** — bbox + severity + weather + hour-of-day
  applied at SQL level for cheap, indexable queries.

---

## ✦ Endpoints

| | |
|--|--|
| `GET  /api/accidents`               | bbox query w/ severity/weather/hour filters |
| `GET  /api/accidents/nearest`       | KNN by radius (PostGIS) |
| `GET  /api/accidents/recent-stream` | tail of streamed events |
| `GET  /api/hotspots/cells`          | H3 cells + boundary GeoJSON |
| `GET  /api/hotspots/clusters`       | DBSCAN / HDBSCAN clusters |
| `GET  /api/analytics/kpi`           | KPI snapshot |
| `GET  /api/analytics/severity`      | severity histogram |
| `GET  /api/analytics/hourly`        | hour-of-day distribution |
| `GET  /api/analytics/weather`       | weather × severity bucketing |
| `GET  /api/analytics/dangerous-roads`| road-level risk ranking |
| `GET  /api/analytics/stream-windows`| 5/15/60-minute rolling aggregates |
| `GET  /api/ml/status`               | model status / training metrics |
| `POST /api/ml/predict`              | single-event risk inference |
| `WS   /api/streaming/ws`            | real-time event fan-out |
| `GET  /api/streaming/sse`           | SSE alternative |

OpenAPI: <http://localhost:8000/docs>

---

## ✦ Visual design

- Dark transportation operations-center theme.
- Glassmorphism panels + neon cyan / violet / amber accent palette.
- Animated WebSocket pulses on the live feed.
- Risk-band colour scale shared between map, KPIs, and feed for readability.

---

## ✦ Repo layout

```
.
├── docker-compose.yml         # 7-service stack (postgis, kafka, zk, backend, consumer, producer, frontend)
├── data/                      # raw + processed datasets (gitignored)
├── docs/ARCHITECTURE.md       # full system architecture
├── backend/
│   ├── Dockerfile · requirements.txt
│   ├── scripts/
│   │   ├── init_db.sql        # PostGIS schema + indexes + rolling aggregates
│   │   └── seed_data.py       # synthetic / CSV bulk loader
│   └── app/
│       ├── main.py · config.py · database.py · logging.py
│       ├── models/            # SQLAlchemy ORM
│       ├── schemas/           # Pydantic v2
│       ├── repositories/      # SQL data access
│       ├── services/          # H3, clustering, risk
│       ├── ml/                # features, train, inference
│       ├── streaming/         # producer, consumer, ws_manager, processor
│       ├── etl/               # ingest, synthetic generator
│       └── routers/           # FastAPI routes
└── frontend/
    ├── Dockerfile · nginx.conf · package.json · vite.config.ts
    └── src/
        ├── App.tsx · main.tsx · types.ts · index.css
        ├── api/                # REST + WS clients
        ├── store/              # Zustand UI state
        ├── hooks/              # WebSocket subscription
        └── components/
            ├── Layout/         # Topbar, Sidebar, StatusBar
            ├── Map/            # Deck.gl + Mapbox view + layers
            └── Panels/         # KPI strip, charts, live feed, hotspot table
```

---

## ✦ Acknowledgements & inspiration

CrashIntel takes architectural / analytical / visualization inspiration
from the broader transportation analytics and geospatial visual analytics
research community — including:

- Predictive crash analytics for traffic safety using deep learning.
- The TAP (Traffic Accident Prediction) graph-based repository.
- Network-based traffic crash risk assessment.
- AI-based crash severity prediction and feature-importance analysis.
- CARTO-style dynamic accident hotspot visual analytics.
- Real-world systems: INRIX, CARTO, FeGiS, and modern smart-city
  transportation operations centers.

The implementation here is a **deployable, end-to-end original system** —
nothing is copied from the source papers or systems.

---

## ✦ License

MIT — see [`LICENSE`](LICENSE) (drop in your preferred license file).
