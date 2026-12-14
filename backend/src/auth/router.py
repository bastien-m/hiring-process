import uuid
from typing import Any

from fastapi import APIRouter, Response, status

from src.auth import service
from src.auth.config import get_auth_settings
from src.auth.dependencies import CurrentUserDep, JwtSecretDep, RefreshTokenCookie
from src.auth.exceptions import NotAuthenticated
from src.auth.schemas import AccessTokenResponse, SigninRequest
from src.database import SessionDep
from src.schemas import ErrorResponse
from src.users.schemas import UserResponse

REFRESH_TOKEN_COOKIE = "refresh_token"

router = APIRouter(tags=["auth"])


def unauthorized(description: str) -> dict[int | str, dict[str, Any]]:
    return {status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse, "description": description}}


def access_token_response(response: Response, user_id: uuid.UUID, secret: str) -> AccessTokenResponse:
    response.headers["Cache-Control"] = "no-store"
    lifetime = get_auth_settings().access_token_lifetime
    return AccessTokenResponse(
        access_token=service.create_access_token(user_id, secret, lifetime), expires_in=int(lifetime.total_seconds())
    )


@router.post("/signin", responses=unauthorized("Incorrect email or password"))
async def signin(
    data: SigninRequest, response: Response, session: SessionDep, secret: JwtSecretDep
) -> AccessTokenResponse:
    """Returns an access token, and sets the refresh token in a cookie."""
    settings = get_auth_settings()
    user = await service.authenticate(session, email=data.email, password=data.password)
    refresh_token = await service.create_refresh_token(session, user.id, settings.refresh_token_lifetime)
    response.set_cookie(
        REFRESH_TOKEN_COOKIE,
        refresh_token,
        max_age=int(settings.refresh_token_lifetime.total_seconds()),
        httponly=True,
        secure=settings.secure_cookie,
        # Other sites can't make the browser send it
        samesite="strict",
    )
    return access_token_response(response, user.id, secret)


@router.post("/refresh", responses=unauthorized("Not signed in, or signed in too long ago"))
async def refresh(
    response: Response, session: SessionDep, secret: JwtSecretDep, refresh_token: RefreshTokenCookie = None
) -> AccessTokenResponse:
    """Returns a new access token, using the refresh token cookie."""
    if refresh_token is None:
        raise NotAuthenticated
    user_id = await service.read_refresh_token(session, refresh_token)
    return access_token_response(response, user_id, secret)


@router.post("/signout", status_code=status.HTTP_204_NO_CONTENT)
async def signout(response: Response, session: SessionDep, refresh_token: RefreshTokenCookie = None) -> None:
    """Signs this browser out. An access token already issued still works until it expires."""
    if refresh_token is not None:
        await service.delete_refresh_token(session, refresh_token)
    response.delete_cookie(
        REFRESH_TOKEN_COOKIE, httponly=True, secure=get_auth_settings().secure_cookie, samesite="strict"
    )


@router.get("/me", responses=unauthorized("Not signed in"))
async def read_current_user(user: CurrentUserDep) -> UserResponse:
    return UserResponse.model_validate(user)
