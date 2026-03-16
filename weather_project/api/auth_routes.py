from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from api.deps import get_auth_manager
from models.user_models import TokenResponse, UserCreate, UserLogin, UserOut
from services.auth_service import AuthError, AuthManager

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate, auth: AuthManager = Depends(get_auth_manager)) -> UserOut:
    try:
        user_id = auth.register_user(payload.username, payload.email, payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    user = auth.repo.get_user_by_id(user_id)
    return UserOut(
        id=user["id"],
        username=user["username"],
        email=user["email"],
        created_at=user["created_at"],
    )


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLogin, auth: AuthManager = Depends(get_auth_manager)) -> TokenResponse:
    try:
        result = auth.login_user(payload.username, payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return TokenResponse(access_token=result["token"], expires_at=result["expires_at"])


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def logout_user(
    request: Request,
    auth: AuthManager = Depends(get_auth_manager),
) -> Response:
    credentials = request.headers.get("Authorization", "")
    if not credentials.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = credentials.replace("Bearer ", "", 1)
    auth.logout(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
