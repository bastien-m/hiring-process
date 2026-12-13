from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from src.config import Settings, get_settings

CONNECT_TIMEOUT_SECONDS = 3


def build_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.database_url,
        # Replaces dead connections, so the API recovers after a database restart
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )


async def get_engine() -> AsyncIterator[AsyncEngine]:
    """The application's only engine, created at startup and closed at shutdown.

    Creating it fails if the configuration is invalid, but does not need the database to be up.
    """
    engine = build_engine(get_settings())
    try:
        yield engine
    finally:
        await engine.dispose()


EngineDep = Annotated[AsyncEngine, Depends(get_engine, scope="lifespan")]


async def get_session(engine: EngineDep) -> AsyncIterator[AsyncSession]:
    """One session per request. Endpoints commit explicitly; anything uncommitted is rolled back."""
    # Without expire_on_commit=False, reading an object after a commit would trigger a query, which fails in async code
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
