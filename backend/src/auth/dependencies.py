from typing import Annotated

from fastapi import Cookie, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth import service
from src.auth.config import get_auth_settings
from src.auth.exceptions import NotAuthenticated
from src.database import SessionDep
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


# Add it to an endpoint to require a signed-in user
CurrentUserDep = Annotated[User, Depends(get_current_user)]
