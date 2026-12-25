"""All settings, read from environment variables (`.env` in development)."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql://postgres:postgres@localhost:5432/unified"
    web_url: str = "http://localhost:3000"

    # Numbers the PM may change ([PROPOSED] in the specs) stay here, in one place.
    job_max_attempts: int = 3
    job_retry_wait_seconds: int = 5
    job_fast_concurrency: int = 10
    job_slow_concurrency: int = 2
    job_shutdown_timeout_seconds: int = 10
    job_poll_seconds: float = 5  # new jobs start at once; retries and scheduled jobs wait for this
    job_stalled_check_seconds: int = 60
    sse_heartbeat_seconds: float = 15

    @property
    def sqlalchemy_url(self) -> str:
        """SQLAlchemy needs the driver name in the address; psycopg itself doesn't accept it."""
        return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
