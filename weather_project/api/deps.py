from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from services.auth_service import AuthError, AuthManager
from services.analytics_service import WeatherAnalyzer
from services.weather_service import WeatherService

security = HTTPBearer()


def get_auth_manager(request: Request) -> AuthManager:
    return request.app.state.auth_manager


def get_weather_service(request: Request) -> WeatherService:
    return request.app.state.weather_service


def get_weather_analyzer(request: Request) -> WeatherAnalyzer:
    return request.app.state.weather_analyzer


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth: AuthManager = Depends(get_auth_manager),
) -> dict:
    try:
        return auth.validate_token(credentials.credentials)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
