from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from api.deps import get_current_user, get_weather_service
from models.user_models import FavoriteRequest, FavoriteResponse
from services.weather_service import WeatherService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/favorites", response_model=FavoriteResponse)
def list_favorites(
    user: dict = Depends(get_current_user),
    service: WeatherService = Depends(get_weather_service),
) -> FavoriteResponse:
    cities = service.repo.list_favorites(user["id"])
    return FavoriteResponse(cities=cities)


@router.post("/favorites", response_model=FavoriteResponse, status_code=status.HTTP_201_CREATED)
def add_favorite(
    payload: FavoriteRequest,
    user: dict = Depends(get_current_user),
    service: WeatherService = Depends(get_weather_service),
) -> FavoriteResponse:
    city = payload.city
    if not city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="City is required")
    service.repo.add_favorite(user["id"], city)
    cities = service.repo.list_favorites(user["id"])
    return FavoriteResponse(cities=cities)


@router.delete("/favorites", response_model=FavoriteResponse)
def remove_favorite(
    payload: FavoriteRequest,
    user: dict = Depends(get_current_user),
    service: WeatherService = Depends(get_weather_service),
) -> FavoriteResponse:
    service.repo.remove_favorite(user["id"], payload.city)
    cities = service.repo.list_favorites(user["id"])
    return FavoriteResponse(cities=cities)
