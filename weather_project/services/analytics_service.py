from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from statistics import mean
from typing import Optional

from database.repository import WeatherRepository
from models.weather_models import TrendPoint, WeatherRecord


class WeatherAnalyzer:
    """Analytics engine for historical weather data."""

    def __init__(self, repo: WeatherRepository) -> None:
        self.repo = repo

    def temperature_trend(self, city: str, days: int = 7) -> list[TrendPoint]:
        history = self.repo.get_weather_history(city, days)
        grouped: dict[date, list[float]] = defaultdict(list)
        for record in history:
            timestamp = datetime.fromisoformat(record["timestamp"])
            temp = record.get("temperature")
            if temp is None:
                continue
            grouped[timestamp.date()].append(float(temp))

        trend: list[TrendPoint] = []
        for day, temps in sorted(grouped.items()):
            trend.append(TrendPoint(date=day, average_temp=mean(temps)))
        return trend

    def humidity_stats(self, city: str, days: int = 7) -> dict[str, Optional[float]]:
        history = self.repo.get_weather_history(city, days)
        humidities = [record.get("humidity") for record in history if record.get("humidity") is not None]
        if not humidities:
            return {"min": None, "max": None, "avg": None}
        values = [float(h) for h in humidities]
        return {"min": min(values), "max": max(values), "avg": mean(values)}

    def wind_stats(self, city: str, days: int = 7) -> dict[str, Optional[float]]:
        history = self.repo.get_weather_history(city, days)
        winds = [record.get("wind_speed") for record in history if record.get("wind_speed") is not None]
        if not winds:
            return {"min": None, "max": None, "avg": None}
        values = [float(w) for w in winds]
        return {"min": min(values), "max": max(values), "avg": mean(values)}

    def recent_cities(self, minutes: int = 180) -> list[str]:
        return self.repo.list_recent_cities(minutes)

    def summarize_history(self, city: str, days: int = 7) -> dict[str, Optional[float]]:
        temps = [record.get("temperature") for record in self.repo.get_weather_history(city, days)]
        temps = [float(t) for t in temps if t is not None]
        if not temps:
            return {"min": None, "max": None, "avg": None}
        return {"min": min(temps), "max": max(temps), "avg": mean(temps)}
