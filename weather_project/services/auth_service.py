from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from database.repository import WeatherRepository
from utils.security import TokenError, create_token, hash_password, verify_password, verify_token
from utils.helpers import utcnow


class AuthError(Exception):
    """Domain error for authentication failures."""


def _parse_iso(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp)


class AuthManager:
    """Authentication and authorization manager."""

    def __init__(self, repo: WeatherRepository, secret_key: str, session_ttl_hours: int) -> None:
        self.repo = repo
        self.secret_key = secret_key
        self.session_ttl_hours = session_ttl_hours

    def register_user(self, username: str, email: str, password: str) -> int:
        if self.repo.get_user_by_username(username):
            raise AuthError("Username already exists")
        if self.repo.get_user_by_email(email):
            raise AuthError("Email already registered")
        password_hash = hash_password(password)
        return self.repo.create_user(username, email, password_hash)

    def login_user(self, username: str, password: str) -> dict[str, Any]:
        user = self.repo.get_user_by_username(username)
        if not user:
            raise AuthError("Invalid credentials")
        if not verify_password(password, user["password_hash"]):
            raise AuthError("Invalid credentials")
        expires_at = utcnow() + timedelta(hours=self.session_ttl_hours)
        token = create_token(user["id"], self.secret_key, expires_at)
        self.repo.create_session(user["id"], token, expires_at)
        return {"token": token, "expires_at": expires_at, "user": user}

    def validate_token(self, token: str) -> dict[str, Any]:
        try:
            payload = verify_token(token, self.secret_key)
        except TokenError as exc:
            raise AuthError(str(exc)) from exc

        session = self.repo.get_session(token)
        if not session:
            raise AuthError("Session not found")
        expires_at = _parse_iso(session["expires_at"]).replace(tzinfo=timezone.utc)
        if utcnow() > expires_at:
            self.repo.delete_session(token)
            raise AuthError("Session expired")

        user = self.repo.get_user_by_id(int(payload["sub"]))
        if not user:
            raise AuthError("User not found")
        return user

    def logout(self, token: str) -> None:
        self.repo.delete_session(token)
