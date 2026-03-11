from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from api.deps import get_current_user, get_weather_analyzer
from models.weather_models import TrendPoint
from services.analytics_service import WeatherAnalyzer

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/temperature-trend", response_model=list[TrendPoint])
def temperature_trend(
    city: str = Query(..., min_length=1),
    days: int = Query(7, ge=1, le=30),
    _: dict = Depends(get_current_user),
    analyzer: WeatherAnalyzer = Depends(get_weather_analyzer),
) -> list[TrendPoint]:
    return analyzer.temperature_trend(city, days)


@router.get("/humidity-stats")
def humidity_stats(
    city: str = Query(..., min_length=1),
    days: int = Query(7, ge=1, le=30),
    _: dict = Depends(get_current_user),
    analyzer: WeatherAnalyzer = Depends(get_weather_analyzer),
) -> dict:
    return analyzer.humidity_stats(city, days)


@router.get("/wind-stats")
def wind_stats(
    city: str = Query(..., min_length=1),
    days: int = Query(7, ge=1, le=30),
    _: dict = Depends(get_current_user),
    analyzer: WeatherAnalyzer = Depends(get_weather_analyzer),
) -> dict:
    return analyzer.wind_stats(city, days)


@router.get("/recent-cities")
def recent_cities(
    minutes: int = Query(180, ge=10, le=1440),
    _: dict = Depends(get_current_user),
    analyzer: WeatherAnalyzer = Depends(get_weather_analyzer),
) -> list[str]:
    return analyzer.recent_cities(minutes)
