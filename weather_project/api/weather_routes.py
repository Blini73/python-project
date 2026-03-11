from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_current_user, get_weather_service
from models.weather_models import ForecastResponse, HistoryResponse, WeatherResponse
from services.weather_service import WeatherNotFound, WeatherService, WeatherSourceUnavailable

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/current/{city}", response_model=WeatherResponse)
def current_weather(
    city: str,
    force_refresh: bool = Query(False, description="Bypass cache"),
    service: WeatherService = Depends(get_weather_service),
) -> WeatherResponse:
    try:
        record = service.get_current_weather(city, force_refresh=force_refresh)
    except WeatherNotFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except WeatherSourceUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return WeatherResponse(
        city=record.city,
        temperature=record.temperature,
        humidity=record.humidity,
        wind_speed=record.wind_speed,
        timestamp=record.timestamp,
        source=record.source,
        alert=service.build_alert(record),
    )


@router.get("/forecast/{city}", response_model=ForecastResponse)
def forecast_weather(
    city: str,
    service: WeatherService = Depends(get_weather_service),
) -> ForecastResponse:
    try:
        days = service.get_forecast(city)
    except WeatherNotFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Forecast unavailable") from exc
    return ForecastResponse(city=city, days=days)


@router.get("/history/{city}", response_model=HistoryResponse)
def history_weather(
    city: str,
    days: int = Query(7, ge=1, le=30),
    _: dict = Depends(get_current_user),
    service: WeatherService = Depends(get_weather_service),
) -> HistoryResponse:
    records = service.get_history(city, days=days)
    return HistoryResponse(city=city, records=records)
