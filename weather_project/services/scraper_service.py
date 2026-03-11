from __future__ import annotations

from typing import Optional

from scraper.weather_scraper import ScrapedWeather, WeatherScraper


class ScraperService:
    """Service wrapper for HTML weather scraping."""

    def __init__(self) -> None:
        self.scraper = WeatherScraper()

    def get_current_weather(self, city: str) -> Optional[ScrapedWeather]:
        return self.scraper.scrape_current_weather(city)
