"""Application-wide configuration.

All configuration is centralised here and sourced from environment variables
(optionally via a local ``.env`` file). Nothing else in the codebase should
read ``os.environ`` directly, which keeps secrets in one auditable place.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are resolved in this order (highest priority first):
    constructor args -> environment variables -> ``.env`` file -> defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- General -----------------------------------------------------------
    PROJECT_NAME: str = "SupportDesk"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # --- Database ----------------------------------------------------------
    # SQLAlchemy URL. Uses the psycopg2 driver by default (PostgreSQL).
    DATABASE_URL: str = (
        "postgresql+psycopg2://supportdesk:supportdesk@localhost:5433/supportdesk"
    )

    # --- Security / JWT ----------------------------------------------------
    # MUST be overridden in production via the environment.
    JWT_SECRET_KEY: str = "insecure-development-key-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- CORS --------------------------------------------------------------
    # Comma-separated list of allowed origins for the (optional) frontend.
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins(self) -> list[str]:
        """Return CORS origins as a clean list."""
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance (read once per process)."""
    return Settings()


settings = get_settings()
