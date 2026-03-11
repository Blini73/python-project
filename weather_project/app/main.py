from __future__ import annotations

import logging
import threading
import time
from typing import Optional

from fastapi import FastAPI

from api.analytics_routes import router as analytics_router
from api.auth_routes import router as auth_router
from api.user_routes import router as user_router
from api.weather_routes import router as weather_router
from app.config import settings
from database.db import init_db
from database.repository import WeatherRepository
from services.analytics_service import WeatherAnalyzer
from services.auth_service import AuthManager
from services.scraper_service import ScraperService
from services.weather_service import WeatherService


logger = logging.getLogger("weatherscope")


def _configure_logging() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _background_update_loop(app: FastAPI, stop_event: threading.Event) -> None:
    interval_seconds = settings.background_interval_minutes * 60
    logger.info("Background updater started (interval=%s minutes)", settings.background_interval_minutes)
    while not stop_event.is_set():
        try:
            cities = app.state.weather_service.repo.list_all_favorite_cities()
            if cities:
                logger.info("Refreshing %s favorite cities", len(cities))
                app.state.weather_service.refresh_cities(cities)
        except Exception as exc:
            logger.warning("Background update failed: %s", exc)
        stop_event.wait(interval_seconds)


def create_app() -> FastAPI:
    _configure_logging()
    init_db(settings.db_path)

    app = FastAPI(title="WeatherScope API", version="1.0.0")

    repo = WeatherRepository(settings.db_path)
    scraper = ScraperService()
    weather_service = WeatherService(repo, scraper, settings)
    auth_manager = AuthManager(repo, settings.secret_key, settings.session_ttl_hours)
    analyzer = WeatherAnalyzer(repo)

    app.state.weather_service = weather_service
    app.state.auth_manager = auth_manager
    app.state.weather_analyzer = analyzer

    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(weather_router)
    app.include_router(analytics_router)

    @app.on_event("startup")
    def on_startup() -> None:
        if settings.background_updates:
            stop_event = threading.Event()
            thread = threading.Thread(target=_background_update_loop, args=(app, stop_event), daemon=True)
            app.state.background_stop_event = stop_event
            app.state.background_thread = thread
            thread.start()

    @app.on_event("shutdown")
    def on_shutdown() -> None:
        stop_event: Optional[threading.Event] = getattr(app.state, "background_stop_event", None)
        if stop_event:
            stop_event.set()
            time.sleep(0.1)

    return app


app = create_app()
