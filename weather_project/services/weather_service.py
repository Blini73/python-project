from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

import requests

from app.config import Settings
from database.repository import WeatherRepository
from models.weather_models import ForecastDay, WeatherRecord
from services.scraper_service import ScraperService
from utils.helpers import normalize_city, utcnow, weather_alert


class WeatherSourceUnavailable(Exception):
    """Raised when all weather sources fail."""


class WeatherNotFound(Exception):
    """Raised when a city cannot be resolved."""


class WeatherService:
    """Primary weather workflow combining API, caching, and scraping."""

    def __init__(self, repo: WeatherRepository, scraper: ScraperService, settings: Settings) -> None:
        self.repo = repo
        self.scraper = scraper
        self.settings = settings
        self.session = requests.Session()

    def get_current_weather(self, city: str, force_refresh: bool = False) -> WeatherRecord:
        city_norm = normalize_city(city)
        if not force_refresh:
            cached = self.repo.get_latest_weather(city_norm, self.settings.cache_ttl_minutes)
            if cached:
                return WeatherRecord(**cached)

        try:
            record = self._fetch_current_from_api(city_norm)
            self.repo.insert_weather_record(
                city_norm,
                record.temperature,
                record.humidity,
                record.wind_speed,
                record.timestamp,
                record.source,
            )
            return record
        except Exception:
            if self.settings.scraper_fallback:
                scraped = self.scraper.get_current_weather(city_norm)
                if scraped:
                    record = WeatherRecord(
                        city=city_norm,
                        temperature=scraped.temperature,
                        humidity=scraped.humidity,
                        wind_speed=scraped.wind_speed,
                        timestamp=utcnow(),
                        source=scraped.source,
                    )
                    self.repo.insert_weather_record(
                        city_norm,
                        record.temperature,
                        record.humidity,
                        record.wind_speed,
                        record.timestamp,
                        record.source,
                    )
                    return record
        raise WeatherSourceUnavailable("Weather data unavailable from API and scraper")

    def get_forecast(self, city: str) -> list[ForecastDay]:
        city_norm = normalize_city(city)
        geo = self._geocode_city(city_norm)
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": geo["latitude"],
            "longitude": geo["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "UTC",
        }
        response = self.session.get(url, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        daily = payload.get("daily", {})
        dates = daily.get("time", [])
        tmax = daily.get("temperature_2m_max", [])
        tmin = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_sum", [])
        days: list[ForecastDay] = []
        for idx, day_str in enumerate(dates):
            day = ForecastDay(
                date=date.fromisoformat(day_str),
                temp_max=tmax[idx] if idx < len(tmax) else None,
                temp_min=tmin[idx] if idx < len(tmin) else None,
                precipitation=precip[idx] if idx < len(precip) else None,
            )
            days.append(day)
        return days

    def get_history(self, city: str, days: int = 7) -> list[WeatherRecord]:
        city_norm = normalize_city(city)
        history = self.repo.get_weather_history(city_norm, days=days)
        if history:
            return [WeatherRecord(**record) for record in history]
        backfilled = self._backfill_history(city_norm, days)
        return backfilled

    def refresh_cities(self, cities: list[str]) -> None:
        for city in cities:
            try:
                self.get_current_weather(city, force_refresh=True)
            except WeatherSourceUnavailable:
                continue

    def _fetch_current_from_api(self, city: str) -> WeatherRecord:
        if self.settings.weather_api_key:
            record = self._fetch_current_from_openweather(city)
        else:
            record = self._fetch_current_from_open_meteo(city)
        return record

    def _fetch_current_from_open_meteo(self, city: str) -> WeatherRecord:
        geo = self._geocode_city(city)
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": geo["latitude"],
            "longitude": geo["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "timezone": "UTC",
        }
        response = self.session.get(url, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        current = payload.get("current")
        if not current:
            raise WeatherSourceUnavailable("Current weather missing from API")
        timestamp = datetime.fromisoformat(current["time"]).replace(tzinfo=timezone.utc)
        return WeatherRecord(
            city=city,
            temperature=current.get("temperature_2m"),
            humidity=current.get("relative_humidity_2m"),
            wind_speed=current.get("wind_speed_10m"),
            timestamp=timestamp,
            source="api:open-meteo",
        )

    def _fetch_current_from_openweather(self, city: str) -> WeatherRecord:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"q": city, "appid": self.settings.weather_api_key, "units": "metric"}
        response = self.session.get(url, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        if "main" not in payload:
            raise WeatherSourceUnavailable("OpenWeather payload missing data")
        timestamp = datetime.fromtimestamp(payload.get("dt", utcnow().timestamp()), tz=timezone.utc)
        return WeatherRecord(
            city=city,
            temperature=payload["main"].get("temp"),
            humidity=payload["main"].get("humidity"),
            wind_speed=payload.get("wind", {}).get("speed"),
            timestamp=timestamp,
            source="api:openweather",
        )

    def _geocode_city(self, city: str) -> dict[str, float]:
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": city, "count": 1}
        response = self.session.get(url, params=params, timeout=10)
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results")
        if not results:
            raise WeatherNotFound(f"City not found: {city}")
        result = results[0]
        return {
            "latitude": float(result["latitude"]),
            "longitude": float(result["longitude"]),
        }

    def _backfill_history(self, city: str, days: int) -> list[WeatherRecord]:
        """Attempt to backfill historical data using Open-Meteo archive API."""
        try:
            geo = self._geocode_city(city)
        except WeatherNotFound:
            return []

        end_date = utcnow().date()
        start_date = end_date - timedelta(days=days)
        url = "https://archive-api.open-meteo.com/v1/archive"
        params = {
            "latitude": geo["latitude"],
            "longitude": geo["longitude"],
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "daily": "temperature_2m_mean,relative_humidity_2m_mean,wind_speed_10m_max",
            "timezone": "UTC",
        }
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
        except requests.RequestException:
            return []

        payload = response.json()
        daily = payload.get("daily", {})
        dates = daily.get("time", [])
        temps = daily.get("temperature_2m_mean", [])
        humidities = daily.get("relative_humidity_2m_mean", [])
        winds = daily.get("wind_speed_10m_max", [])
        records: list[WeatherRecord] = []
        for idx, day_str in enumerate(dates):
            timestamp = datetime.fromisoformat(day_str).replace(tzinfo=timezone.utc)
            record = WeatherRecord(
                city=city,
                temperature=temps[idx] if idx < len(temps) else None,
                humidity=humidities[idx] if idx < len(humidities) else None,
                wind_speed=winds[idx] if idx < len(winds) else None,
                timestamp=timestamp,
                source="api:open-meteo-archive",
            )
            self.repo.insert_weather_record(
                city,
                record.temperature,
                record.humidity,
                record.wind_speed,
                record.timestamp,
                record.source,
            )
            records.append(record)
        return records

    @staticmethod
    def build_alert(record: WeatherRecord) -> Optional[str]:
        return weather_alert(record.temperature)
