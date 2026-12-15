import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from asyncer import asyncify
from pydantic import SecretStr
from sqlmodel import col, delete, select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.auth.exceptions import InvalidCredentials, NotAuthenticated
from src.auth.models import RefreshToken
from src.users.models import User
from src.users.service import password_hasher

JWT_ALGORITHM = "HS256"

# Checked when the email is unknown, so that the response takes as long as for a wrong password
DUMMY_PASSWORD_HASH = password_hasher.hash(secrets.token_urlsafe())


async def authenticate(session: AsyncSession, email: str, password: SecretStr) -> User:
    user = (await session.exec(select(User).where(User.email == email))).one_or_none()
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    is_password_correct = await asyncify(password_hasher.verify)(password.get_secret_value(), password_hash)
    if user is None or not is_password_correct:
        raise InvalidCredentials
    return user


def create_access_token(user_id: uuid.UUID, secret: str, lifetime: timedelta) -> str:
    now = datetime.now(UTC)
    return jwt.encode({"sub": str(user_id), "iat": now, "exp": now + lifetime}, secret, algorithm=JWT_ALGORITHM)


def read_access_token(token: str, secret: str) -> uuid.UUID:
    """The id of the user the token was created for."""
    try:
        claims = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM], options={"require": ["sub", "exp"]})
        return uuid.UUID(claims["sub"])
    except jwt.InvalidTokenError, ValueError:
        raise NotAuthenticated from None


def hash_refresh_token(token: str) -> str:
    # A fast hash is enough: unlike a password, the token is random and can't be guessed
    return hashlib.sha256(token.encode()).hexdigest()


async def create_refresh_token(session: AsyncSession, user_id: uuid.UUID, lifetime: timedelta) -> str:
    now = datetime.now(UTC)
    await session.exec(
        delete(RefreshToken).where(col(RefreshToken.user_id) == user_id, col(RefreshToken.expires_at) <= now)
    )
    token = secrets.token_urlsafe(32)
    session.add(RefreshToken(user_id=user_id, token_hash=hash_refresh_token(token), expires_at=now + lifetime))
    await session.commit()
    return token


async def read_refresh_token(session: AsyncSession, token: str) -> uuid.UUID:
    """The id of the user the token was created for."""
    user_id = (
        await session.exec(
            select(RefreshToken.user_id).where(
                RefreshToken.token_hash == hash_refresh_token(token), RefreshToken.expires_at > datetime.now(UTC)
            )
        )
    ).one_or_none()
    if user_id is None:
        raise NotAuthenticated
    return user_id


async def delete_refresh_token(session: AsyncSession, token: str) -> None:
    await session.exec(delete(RefreshToken).where(col(RefreshToken.token_hash) == hash_refresh_token(token)))
    await session.commit()
