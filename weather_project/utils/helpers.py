from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Iterable, Optional

CITY_SUGGESTIONS = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio",
    "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville", "Fort Worth", "Columbus",
    "Charlotte", "San Francisco", "Indianapolis", "Seattle", "Denver", "Washington",
    "Boston", "El Paso", "Nashville", "Detroit", "Oklahoma City", "Portland", "Las Vegas",
    "Memphis", "Louisville", "Baltimore", "Milwaukee", "Albuquerque", "Tucson", "Fresno",
    "Sacramento", "Kansas City", "Atlanta", "Omaha", "Raleigh", "Miami", "Long Beach",
    "Virginia Beach", "Oakland", "Minneapolis", "Tulsa", "Tampa", "New Orleans",
    "London", "Paris", "Berlin", "Madrid", "Rome", "Vienna", "Prague", "Warsaw",
    "Budapest", "Bucharest", "Istanbul", "Cairo", "Lagos", "Nairobi", "Johannesburg",
    "Mumbai", "Delhi", "Bangalore", "Singapore", "Tokyo", "Seoul", "Sydney", "Melbourne",
    "Toronto", "Vancouver", "Montreal", "Mexico City", "Sao Paulo", "Buenos Aires",
]


def utcnow() -> datetime:
    """Timezone-aware UTC now."""
    return datetime.now(timezone.utc)


def normalize_city(city: str) -> str:
    """Normalize city naming for consistent storage."""
    return re.sub(r"\s+", " ", city.strip()).title()


def suggest_cities(query: str, limit: int = 6) -> list[str]:
    """Return auto-suggestions for a city query."""
    query_norm = query.strip().lower()
    if not query_norm:
        return []
    matches = [city for city in CITY_SUGGESTIONS if query_norm in city.lower()]
    return matches[:limit]


def extract_number(text: str) -> Optional[float]:
    """Extract the first float-like number from a string."""
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def weather_alert(temperature_c: Optional[float]) -> Optional[str]:
    """Return a human-friendly alert based on temperature thresholds."""
    if temperature_c is None:
        return None
    if temperature_c >= 35:
        return "Heat alert: Extreme temperatures detected."
    if temperature_c <= -10:
        return "Cold alert: Extreme temperatures detected."
    return None


def unique_preserve_order(items: Iterable[str]) -> list[str]:
    """Return list of unique items while preserving first-seen order."""
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
