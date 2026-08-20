"""
Central application settings, loaded from environment variables (.env).
Using pydantic-settings so every config value is typed and validated once
at startup instead of being read ad-hoc all over the codebase.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core services
    database_url: str = "postgresql://reco_user:reco_pass@localhost:5432/reco_db"
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    jwt_secret_key: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # CORS
    cors_origins: str = "http://localhost:3000"

    # Hybrid recommendation weights (must be configurable per the spec)
    hybrid_weight_popularity: float = 0.2
    hybrid_weight_collaborative: float = 0.4
    hybrid_weight_content: float = 0.4

    # Caching
    recommendation_cache_ttl_seconds: int = 300

    # Redis Streams
    events_stream_name: str = "user_events_stream"
    events_consumer_group: str = "event_workers"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
