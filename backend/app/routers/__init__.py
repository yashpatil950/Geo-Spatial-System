from .accidents import router as accidents_router
from .hotspots import router as hotspots_router
from .analytics import router as analytics_router
from .ml import router as ml_router
from .streaming import router as streaming_router

__all__ = [
    "accidents_router",
    "hotspots_router",
    "analytics_router",
    "ml_router",
    "streaming_router",
]
