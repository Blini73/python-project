from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Optional

import sqlite3

from database.db import get_connection
from utils.helpers import normalize_city, utcnow


class WeatherRepository:
    """Data access layer for WeatherScope."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        return get_connection(self.db_path)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {key: row[key] for key in row.keys()}

    # --- Users ---
    def create_user(self, username: str, email: str, password_hash: str) -> int:
        created_at = utcnow().isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (username, email, password_hash, created_at),
            )
            return int(cursor.lastrowid)

    def get_user_by_username(self, username: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            return self._row_to_dict(row) if row else None

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM users WHERE email = ?", (email,))
            row = cursor.fetchone()
            return self._row_to_dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            return self._row_to_dict(row) if row else None

    # --- Sessions ---
    def create_session(self, user_id: int, token: str, expires_at: datetime) -> None:
        created_at = utcnow().isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (user_id, token, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (user_id, token, expires_at.isoformat(), created_at),
            )

    def get_session(self, token: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,))
            row = cursor.fetchone()
            return self._row_to_dict(row) if row else None

    def delete_session(self, token: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))

    # --- Favorites ---
    def add_favorite(self, user_id: int, city: str) -> None:
        city_norm = normalize_city(city)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO favorites (user_id, city) VALUES (?, ?)",
                (user_id, city_norm),
            )

    def remove_favorite(self, user_id: int, city: str) -> None:
        city_norm = normalize_city(city)
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM favorites WHERE user_id = ? AND city = ?",
                (user_id, city_norm),
            )

    def list_favorites(self, user_id: int) -> list[str]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT city FROM favorites WHERE user_id = ?", (user_id,))
            rows = cursor.fetchall()
            cities = {row["city"] for row in rows}
            return sorted(cities)

    def list_all_favorite_cities(self) -> list[str]:
        with self._connect() as conn:
            cursor = conn.execute("SELECT DISTINCT city FROM favorites")
            rows = cursor.fetchall()
            return sorted({row["city"] for row in rows})

    # --- Weather Data ---
    def insert_weather_record(
        self,
        city: str,
        temperature: Optional[float],
        humidity: Optional[float],
        wind_speed: Optional[float],
        timestamp: datetime,
        source: str,
    ) -> int:
        city_norm = normalize_city(city)
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO weather_data (city, temperature, humidity, wind_speed, timestamp, source)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (city_norm, temperature, humidity, wind_speed, timestamp.isoformat(), source),
            )
            return int(cursor.lastrowid)

    def get_latest_weather(self, city: str, max_age_minutes: int) -> Optional[dict[str, Any]]:
        city_norm = normalize_city(city)
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT * FROM weather_data WHERE city = ? ORDER BY timestamp DESC LIMIT 1",
                (city_norm,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            record = self._row_to_dict(row)
            timestamp = datetime.fromisoformat(record["timestamp"]).replace(tzinfo=timezone.utc)
            if utcnow() - timestamp <= timedelta(minutes=max_age_minutes):
                return record
            return None

    def get_weather_history(self, city: str, days: int = 7) -> list[dict[str, Any]]:
        city_norm = normalize_city(city)
        start_time = utcnow() - timedelta(days=days)
        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM weather_data
                WHERE city = ? AND timestamp >= ?
                ORDER BY timestamp ASC
                """,
                (city_norm, start_time.isoformat()),
            )
            rows = cursor.fetchall()
            return [self._row_to_dict(row) for row in rows]

    def list_recent_cities(self, minutes: int = 180) -> list[str]:
        start_time = utcnow() - timedelta(minutes=minutes)
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT DISTINCT city FROM weather_data WHERE timestamp >= ?",
                (start_time.isoformat(),),
            )
            rows = cursor.fetchall()
            return sorted({row["city"] for row in rows})
