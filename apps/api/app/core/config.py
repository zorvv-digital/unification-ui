"""All settings, read from environment variables (`.env` in development)."""

from functools import lru_cache
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql://postgres:postgres@localhost:5432/unified"
    web_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"

    # Outside services. The first choice of each is a stand-in that needs no account.
    auth_provider: Literal["local", "supabase"] = "local"
    local_login_key: str = "only-for-development-not-a-secret"
    supabase_url: str = ""
    email_sender: Literal["log", "brevo"] = "log"
    brevo_api_key: SecretStr = SecretStr("")
    email_from: str = ""
    channel_provider: Literal["fake", "meta"] = "fake"
    storage: Literal["local", "s3"] = "local"
    local_storage_folder: str = ".data/files"
    s3_endpoint: str = ""
    s3_region: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: SecretStr = SecretStr("")
    s3_bucket: str = ""

    # Numbers the PM may change ([PROPOSED] in the specs) stay here, in one place.
    job_max_attempts: int = 3
    job_retry_wait_seconds: int = 5
    job_fast_concurrency: int = 10
    job_slow_concurrency: int = 2
    job_shutdown_timeout_seconds: int = 10
    job_poll_seconds: float = 5  # new jobs start at once; retries and scheduled jobs wait for this
    job_stalled_check_seconds: int = 60
    sse_heartbeat_seconds: float = 15
    invite_days: int = 7
    file_link_seconds: int = 15 * 60
    opt_out_words: tuple[str, ...] = ("stop", "إيقاف")  # the whole message, any letter case
    csv_max_mb: int = 10
    search_similarity: float = 0.4  # 0 to 1: how alike a word must be to be found with a typo
    same_workspace_seconds: int = (
        60  # a second "create business" within this time is a double click
    )

    @model_validator(mode="after")
    def check_services(self) -> Self:
        """A stand-in never runs in production; a real service needs its keys."""
        stand_ins = {
            "AUTH_PROVIDER": "local",
            "EMAIL_SENDER": "log",
            "CHANNEL_PROVIDER": "fake",
            "STORAGE": "local",
        }
        needs = {
            "AUTH_PROVIDER": ["SUPABASE_URL"],
            "EMAIL_SENDER": ["BREVO_API_KEY", "EMAIL_FROM"],
            "CHANNEL_PROVIDER": [],
            "STORAGE": [
                "S3_ENDPOINT",
                "S3_REGION",
                "S3_ACCESS_KEY_ID",
                "S3_SECRET_ACCESS_KEY",
                "S3_BUCKET",
            ],
        }
        for name, stand_in in stand_ins.items():
            if getattr(self, name.lower()) == stand_in:
                if self.environment == "production":
                    raise ValueError(f"{name}={stand_in} is a stand-in: not allowed in production")
            else:
                missing = [key for key in needs[name] if not str(self.secret(key))]
                if missing:
                    raise ValueError(f"{name} needs {', '.join(missing)}")
        return self

    def secret(self, name: str) -> str:
        value = getattr(self, name.lower())
        return value.get_secret_value() if isinstance(value, SecretStr) else value

    @property
    def sqlalchemy_url(self) -> str:
        """SQLAlchemy needs the driver name in the address; psycopg itself doesn't accept it."""
        return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
