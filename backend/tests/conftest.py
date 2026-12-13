import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlmodel import Session

from app.config import Settings, get_settings
from app.db import build_engine, get_engine, get_session
from app.main import app

TEST_DB_NAME = "hiring_test"

# Settings are read on first use, so from here everything in the test process targets the test database
os.environ["DB_NAME"] = TEST_DB_NAME


def create_test_database() -> None:
    admin_engine = build_engine(Settings(db_name="postgres"))
    with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        exists = connection.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB_NAME})
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(Path(__file__).parents[1] / "alembic.ini")


@pytest.fixture(scope="session")
def engine(alembic_config: Config) -> Iterator[Engine]:
    """The test database, emptied and then built by the migrations."""
    if get_settings().db_name != TEST_DB_NAME:
        pytest.exit(f"Refusing to run tests on database {get_settings().db_name!r}", returncode=1)

    create_test_database()
    engine = build_engine(get_settings())
    with engine.begin() as connection:
        # Last check before deleting everything, on the connection that does it
        if connection.scalar(text("SELECT current_database()")) != TEST_DB_NAME:
            pytest.exit("Refusing to reset a database that is not the test database", returncode=1)
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose changes, even committed ones, are undone after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(engine: Engine, session: Session) -> Iterator[TestClient]:
    """An API client using the same session as the test."""
    app.dependency_overrides[get_engine] = lambda: engine
    app.dependency_overrides[get_session] = lambda: session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
