from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite+aiosqlite:///./perch_fastapi.db"

    jwt_secret: str = Field("dev-only-change-me-at-least-32-bytes", min_length=16)
    access_token_expires_in: str = "15m"
    refresh_token_days: int = Field(7, gt=0)

    log_level: str = "INFO"
    allowed_origins: list[str] = Field(default_factory=list)

    api_rate_limit: int = Field(300, gt=0)
    api_rate_window_seconds: int = Field(60, gt=0)
    auth_rate_limit: int = Field(20, gt=0)
    auth_rate_window_seconds: int = Field(15 * 60, gt=0)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    project_root = Path(__file__).resolve().parents[2]
    app_env = os.getenv("APP_ENV", "development")
    return Settings(_env_file=(project_root / ".env", project_root / f".env.{app_env}.local"))


settings = get_settings()
