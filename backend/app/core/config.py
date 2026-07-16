"""
Application configuration.

Settings are loaded from environment variables (and, in local development,
from a `.env` file). This module intentionally contains ONLY infrastructure
configuration — no business logic.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings.

    All values can be overridden via environment variables of the same
    (case-insensitive) name, e.g. `POSTGRES_HOST`, `APP_ENV`, etc.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- General application settings -----------------------------------
    APP_NAME: str = "backend-foundation"
    APP_ENV: str = Field(default="local")  # local | staging | production
    APP_DEBUG: bool = Field(default=True)
    API_V1_PREFIX: str = "/api/v1"

    # --- PostgreSQL settings ----------------------------------------------
    POSTGRES_USER: str = Field(default="postgres")
    POSTGRES_PASSWORD: str = Field(default="postgres")
    POSTGRES_HOST: str = Field(default="localhost")
    POSTGRES_PORT: int = Field(default=5432)
    POSTGRES_DB: str = Field(default="app_db")

    # --- SQLAlchemy settings -----------------------------------------------
    SQLALCHEMY_ECHO: bool = Field(default=False)
    SQLALCHEMY_POOL_SIZE: int = Field(default=5)
    SQLALCHEMY_MAX_OVERFLOW: int = Field(default=10)

    @property
    def DATABASE_URL(self) -> str:
        """Async SQLAlchemy connection string (asyncpg driver)."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def SYNC_DATABASE_URL(self) -> str:
        """Sync SQLAlchemy connection string (psycopg driver), used by Alembic."""
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once per process)."""
    return Settings()


settings = get_settings()
