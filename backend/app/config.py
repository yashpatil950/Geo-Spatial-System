from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = Field("development", alias="ENVIRONMENT")
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    # Database
    postgres_host: str = Field("postgis", alias="POSTGRES_HOST")
    postgres_port: int = Field(5432, alias="POSTGRES_PORT")
    postgres_user: str = Field("geo", alias="POSTGRES_USER")
    postgres_password: str = Field("geo", alias="POSTGRES_PASSWORD")
    postgres_db: str = Field("crashintel", alias="POSTGRES_DB")

    # Kafka
    kafka_bootstrap_servers: str = Field("kafka:9092", alias="KAFKA_BOOTSTRAP_SERVERS")
    topic_crash_events: str = Field("crash-events", alias="KAFKA_TOPIC_CRASH_EVENTS")
    topic_risk_predictions: str = Field("risk-predictions", alias="KAFKA_TOPIC_RISK_PREDICTIONS")
    topic_hotspot_updates: str = Field("hotspot-updates", alias="KAFKA_TOPIC_HOTSPOT_UPDATES")
    topic_weather_events: str = Field("weather-events", alias="KAFKA_TOPIC_WEATHER_EVENTS")

    # Streaming sim
    stream_rate_hz: float = Field(4.0, alias="STREAM_RATE_HZ")
    stream_replay_mode: str = Field("accelerated", alias="STREAM_REPLAY_MODE")
    stream_batch_size: int = Field(1, alias="STREAM_BATCH_SIZE")
    data_path: str = Field("/data/raw/us_accidents.csv", alias="DATA_PATH")

    # ML
    ml_model_path: str = Field(
        "/app/app/ml/artifacts/severity_model.joblib", alias="ML_MODEL_PATH"
    )
    ml_feature_schema_path: str = Field(
        "/app/app/ml/artifacts/feature_schema.json", alias="ML_FEATURE_SCHEMA_PATH"
    )

    # H3
    h3_resolution: int = Field(7, alias="H3_RESOLUTION")

    # CORS
    cors_origins: str = Field(
        "http://localhost:5173,http://localhost:3000", alias="CORS_ORIGINS"
    )

    # Backend ingest URL used by consumer
    backend_ingest_url: str = Field(
        "http://backend:8000/api/streaming/ingest", alias="BACKEND_INGEST_URL"
    )

    @property
    def db_url_sync(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def db_url_async(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
