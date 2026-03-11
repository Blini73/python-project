from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

from utils.helpers import extract_number


@dataclass
class ScrapedWeather:
    temperature: Optional[float]
    humidity: Optional[float]
    wind_speed: Optional[float]
    source: str


class WeatherScraper:
    """HTML scraper fallback for current weather conditions."""

    def __init__(self, base_url: str = "https://www.timeanddate.com") -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "WeatherScopeBot/1.0 (+https://example.com) "
                    "Mozilla/5.0 (compatible; WeatherScope; +https://example.com)"
                )
            }
        )

    def scrape_current_weather(self, city: str) -> Optional[ScrapedWeather]:
        """Scrape current weather by searching Timeanddate and opening the first result."""
        search_url = f"{self.base_url}/weather/?query={quote(city)}"
        try:
            search_response = self.session.get(search_url, timeout=10)
            search_response.raise_for_status()
        except requests.RequestException:
            return None

        search_soup = BeautifulSoup(search_response.text, "html.parser")
        result_link = search_soup.select_one("table.zebra a[href*='/weather/']")
        if not result_link or not result_link.get("href"):
            return None

        detail_url = f"{self.base_url}{result_link['href']}"
        try:
            detail_response = self.session.get(detail_url, timeout=10)
            detail_response.raise_for_status()
        except requests.RequestException:
            return None

        detail_soup = BeautifulSoup(detail_response.text, "html.parser")
        temperature = self._parse_temperature(detail_soup)
        humidity = self._parse_fact(detail_soup, "Humidity")
        wind_speed = self._parse_fact(detail_soup, "Wind")

        if temperature is None and humidity is None and wind_speed is None:
            return None

        return ScrapedWeather(
            temperature=temperature,
            humidity=humidity,
            wind_speed=wind_speed,
            source="scrape:timeanddate",
        )

    def _parse_temperature(self, soup: BeautifulSoup) -> Optional[float]:
        temp_node = soup.select_one("#qlook .h2") or soup.select_one(".h2")
        if not temp_node:
            return None
        return extract_number(temp_node.get_text(" ", strip=True))

    def _parse_fact(self, soup: BeautifulSoup, label: str) -> Optional[float]:
        fact_container = soup.select_one("#qfacts")
        if not fact_container:
            return None
        for paragraph in fact_container.select("p"):
            text = paragraph.get_text(" ", strip=True)
            if label.lower() in text.lower():
                return extract_number(text)
        return None
