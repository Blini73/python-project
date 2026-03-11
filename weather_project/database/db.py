from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable


def get_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with sensible defaults."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    """Initialize database schema if it doesn't exist."""
    schema_statements: Iterable[str] = (
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS weather_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            temperature REAL,
            humidity REAL,
            wind_speed REAL,
            timestamp TEXT NOT NULL,
            source TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            city TEXT NOT NULL,
            UNIQUE(user_id, city),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT UNIQUE NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_weather_city_time ON weather_data(city, timestamp);
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id);
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token);
        """,
    )

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        for statement in schema_statements:
            cursor.execute(statement)
        conn.commit()
    finally:
        conn.close()
