from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class WeatherRecord(BaseModel):
    city: str
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    timestamp: datetime
    source: str


class WeatherResponse(BaseModel):
    city: str
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    timestamp: datetime
    source: str
    alert: Optional[str] = None


class ForecastDay(BaseModel):
    date: date
    temp_max: Optional[float] = None
    temp_min: Optional[float] = None
    precipitation: Optional[float] = None


class ForecastResponse(BaseModel):
    city: str
    days: list[ForecastDay]
    source: str = Field(default="api")


class HistoryResponse(BaseModel):
    city: str
    records: list[WeatherRecord]


class TrendPoint(BaseModel):
    date: date
    average_temp: Optional[float] = None
