"""Application configuration loaded from environment / .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core
    environment: str = "development"
    log_level: str = "INFO"
    secret_key: str = "dev-secret-change-me"
    api_token: str = "local-dev-token"
    # Auth: must be EXPLICITLY disabled, decoupled from environment.
    # Defaults to False (auth required). Set AUTH_DISABLED=true only for local dev.
    auth_disabled: bool = False

    # LLM (Vertex AI primary; Gemini Developer API fallback)
    # Vertex AI: requires ADC (`gcloud auth application-default login`) — no key needed.
    # Gemini Developer API: requires GEMINI_API_KEY.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    # Vertex AI settings
    use_vertex: bool = True
    vertex_project: str = "project-1bcc133c-ff5f-4392-9e9"
    vertex_location: str = "us-central1"

    # Database
    database_url: str = "postgresql+psycopg2://cre:cre@localhost:5432/cre"
    # Allow override to sqlite for local testing without Docker
    # e.g. DATABASE_URL=sqlite:///./test.db
    postgres_user: str = "cre"
    postgres_password: str = "cre"
    postgres_db: str = "cre"
    postgres_port: int = 5432

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Map
    osm_tile_url: str = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"

    # Pipeline defaults
    default_bbox: str = "-111.979,33.341,-111.899,33.401"  # Tempe, AZ
    score_threshold: int = 60  # min acquisition_score for outreach

    @property
    def is_dev(self) -> bool:
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
