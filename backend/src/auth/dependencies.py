from typing import Annotated, Any

from fastapi import Cookie, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth import service
from src.auth.config import get_auth_settings
from src.auth.exceptions import NotAuthenticated
from src.database import SessionDep
from src.schemas import ErrorResponse
from src.users.models import User


async def get_jwt_secret() -> str:
    """Read once at startup, so that the API doesn't start without a valid secret."""
    return get_auth_settings().jwt_secret


JwtSecretDep = Annotated[str, Depends(get_jwt_secret, scope="lifespan")]

AccessTokenDep = Annotated[
    HTTPAuthorizationCredentials, Depends(HTTPBearer(description="The access_token returned by POST /signin"))
]

RefreshTokenCookie = Annotated[str | None, Cookie(description="Set by POST /signin and sent by the browser")]


async def get_current_user(access_token: AccessTokenDep, secret: JwtSecretDep, session: SessionDep) -> User:
    user = await session.get(User, service.read_access_token(access_token.credentials, secret))
    if user is None:
        raise NotAuthenticated
    return user


# Requires a signed-in user, on an endpoint or a whole router
CurrentUserDep = Annotated[User, Depends(get_current_user)]

# Documents the error of CurrentUserDep, to pass as `responses` along with it
NOT_AUTHENTICATED_RESPONSE: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse, "description": "Not signed in"}
}
