from __future__ import annotations

from database.db import init_db
from database.repository import WeatherRepository


def test_repository_roundtrip(tmp_path):
    db_path = tmp_path / "weather.db"
    init_db(str(db_path))
    repo = WeatherRepository(str(db_path))
    user_id = repo.create_user("tester", "tester@example.com", "hash")
    repo.add_favorite(user_id, "Seattle")
    favorites = repo.list_favorites(user_id)
    assert "Seattle" in favorites
