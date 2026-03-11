from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class Settings:
    """Application configuration loaded from environment variables."""

    db_path: str = os.getenv("WEATHERSCOPE_DB", str(DATA_DIR / "weather.db"))
    weather_api_key: str = os.getenv("WEATHERSCOPE_API_KEY", "")
    cache_ttl_minutes: int = int(os.getenv("WEATHERSCOPE_CACHE_TTL", "30"))
    session_ttl_hours: int = int(os.getenv("WEATHERSCOPE_SESSION_TTL", "12"))
    scraper_fallback: bool = os.getenv("WEATHERSCOPE_SCRAPER_FALLBACK", "true").lower() == "true"
    background_updates: bool = os.getenv("WEATHERSCOPE_BACKGROUND_UPDATES", "true").lower() == "true"
    background_interval_minutes: int = int(os.getenv("WEATHERSCOPE_BACKGROUND_INTERVAL", "30"))
    log_level: str = os.getenv("WEATHERSCOPE_LOG_LEVEL", "INFO")
    secret_key: str = os.getenv("WEATHERSCOPE_SECRET_KEY", "change-me")


settings = Settings()
