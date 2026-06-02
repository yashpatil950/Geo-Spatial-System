from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from .config import get_settings
from .logging import configure_logging
from .routers import (
    accidents_router,
    analytics_router,
    hotspots_router,
    ml_router,
    streaming_router,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Real-Time Geospatial Crash Risk Intelligence Platform",
        description=(
            "Streaming, spatial analytics, and ML risk-scoring for transportation "
            "safety. PostGIS + H3 + Kafka + FastAPI."
        ),
        version="0.1.0",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(accidents_router)
    app.include_router(hotspots_router)
    app.include_router(analytics_router)
    app.include_router(ml_router)
    app.include_router(streaming_router)

    @app.get("/")
    def root():
        return {
            "name": "crashintel-api",
            "status": "ok",
            "endpoints": [
                "/api/accidents", "/api/hotspots/cells", "/api/hotspots/clusters",
                "/api/analytics/kpi", "/api/analytics/severity", "/api/analytics/hourly",
                "/api/analytics/weather", "/api/analytics/dangerous-roads",
                "/api/analytics/stream-windows",
                "/api/ml/status", "/api/ml/predict",
                "/api/streaming/ws", "/api/streaming/sse",
            ],
        }

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
