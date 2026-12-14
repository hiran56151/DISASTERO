"""Application configuration loaded via pydantic-settings."""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(PROJECT_ROOT / "backend" / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: Literal["development", "production", "test"] = "development"
    APP_NAME: str = "DISASTERO"
    API_V1_PREFIX: str = "/api/v1"

    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    CORS_ORIGIN_REGEX: str = r"https://.*\.(onrender\.com|vercel\.app)"

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'disastero.db').as_posix()}"
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    REDIS_URL: str = ""

    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 480

    DEMO_ADMIN_EMAIL: str = "admin@disastero.local"
    DEMO_ADMIN_PASSWORD: str = ""

    LLM_PROVIDER: Literal["gemini", "openai", "none"] = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEY_FALLBACK: str = ""
    OPENAI_API_KEY: str = ""
    LLM_MODEL: str = "gemini-3.5-flash-lite"

    OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1"
    OPEN_METEO_FLOOD_URL: str = "https://flood-api.open-meteo.com/v1"
    NASA_POWER_BASE_URL: str = "https://power.larc.nasa.gov/api/temporal"
    NDMA_SACHET_RSS_URL: str = "https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml"
    EXTERNAL_API_TIMEOUT_SECONDS: float = 8.0

    MAX_UPLOAD_BYTES: int = Field(default=5 * 1024 * 1024)
    DATA_DIR: Path = PROJECT_ROOT / "data"
    ML_DIR: Path = PROJECT_ROOT / "ml"

    _ephemeral_dev_secret: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def effective_jwt_secret(self) -> str:
        if self.JWT_SECRET and len(self.JWT_SECRET) >= 16:
            return self.JWT_SECRET
        if self.APP_ENV == "production":
            raise RuntimeError("JWT_SECRET must be set (>= 16 chars) in production.")
        if not self._ephemeral_dev_secret:
            self._ephemeral_dev_secret = secrets.token_urlsafe(32)
        return self._ephemeral_dev_secret


@lru_cache
def get_settings() -> Settings:
    return Settings()
