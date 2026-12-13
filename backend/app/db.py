from collections.abc import Iterator
from functools import lru_cache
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


@lru_cache
def get_engine() -> Engine:
    """The application's only engine. Creating it does not connect to the database."""
    return build_engine(get_settings())


def get_session() -> Iterator[Session]:
    """One session per request. Endpoints commit explicitly; anything uncommitted is rolled back."""
    with Session(get_engine()) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
