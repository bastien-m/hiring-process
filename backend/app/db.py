from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlmodel import Session, create_engine

from app.config import Settings, get_settings

CONNECT_TIMEOUT_SECONDS = 3


def build_engine(settings: Settings) -> Engine:
    return create_engine(
        settings.database_url,
        # Replaces dead connections, so the API recovers after a database restart
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )


def get_engine() -> Iterator[Engine]:
    """The application's only engine, created at startup and closed at shutdown.

    Creating it fails if the configuration is invalid, but does not need the database to be up.
    """
    engine = build_engine(get_settings())
    try:
        yield engine
    finally:
        engine.dispose()


EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]


def get_session(engine: EngineDep) -> Iterator[Session]:
    """One session per request. Endpoints commit explicitly; anything uncommitted is rolled back."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
