import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlmodel.ext.asyncio.session import AsyncSession

from src.config import Settings, get_settings
from src.database import build_engine, get_engine, get_session
from src.main import app

TEST_DB_NAME = "hiring_test"

# Settings are read on first use, so from here everything in the test process targets the test database
os.environ["DB_NAME"] = TEST_DB_NAME


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    """Run async tests and fixtures on asyncio, in one event loop: connections can't be shared between loops."""
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
def jwt_secret(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The secret used by the API during the tests, instead of the one in secrets/."""
    secret = "test-secret-of-at-least-32-bytes-long"
    secret_file = tmp_path_factory.mktemp("secrets") / "jwt_secret.txt"
    secret_file.write_text(secret)
    os.environ["AUTH_JWT_SECRET_FILE"] = str(secret_file)
    return secret


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(Path(__file__).parents[1] / "alembic.ini")


def create_test_database() -> None:
    admin_engine = create_engine(Settings(db_name="postgres").database_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB_NAME})
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin_engine.dispose()


def empty_test_database() -> None:
    engine = create_engine(get_settings().database_url)
    with engine.begin() as connection:
        # Last check before deleting everything, on the connection that does it
        if connection.scalar(text("SELECT current_database()")) != TEST_DB_NAME:
            pytest.exit("Refusing to reset a database that is not the test database", returncode=1)
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    engine.dispose()


@pytest.fixture(scope="session")
def migrated_database(alembic_config: Config) -> None:
    """The test database, emptied and then built by the migrations.

    Not async, because Alembic starts its own event loop.
    """
    if get_settings().db_name != TEST_DB_NAME:
        pytest.exit(f"Refusing to run tests on database {get_settings().db_name!r}", returncode=1)

    create_test_database()
    empty_test_database()
    command.upgrade(alembic_config, "head")


@pytest.fixture(scope="session")
async def engine(migrated_database: None) -> AsyncIterator[AsyncEngine]:
    engine = build_engine(get_settings())
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """A session whose changes, even committed ones, are undone after the test."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        await transaction.rollback()


@asynccontextmanager
async def running_client() -> AsyncIterator[AsyncClient]:
    """A client for the started API. Set dependency overrides before: some are read at startup.

    In https, otherwise it wouldn't send back secure cookies.
    """
    async with (
        LifespanManager(app) as manager,
        AsyncClient(transport=ASGITransport(app=manager.app), base_url="https://test") as client,
    ):
        yield client


@pytest.fixture
async def client(engine: AsyncEngine, session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """An API client using the same session as the test."""
    app.dependency_overrides[get_engine] = lambda: engine
    app.dependency_overrides[get_session] = lambda: session
    try:
        async with running_client() as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
async def client_without_database() -> AsyncIterator[AsyncClient]:
    """An API client whose database can't be reached: nothing listens on port 1."""
    engine = build_engine(Settings(db_port=1))
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        async with running_client() as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
