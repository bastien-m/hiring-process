from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.db import build_engine, get_session
from app.main import app


@pytest.fixture
def client_without_database() -> Iterator[TestClient]:
    # Nothing listens on port 1
    engine = build_engine(Settings(db_port=1))

    def get_broken_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_broken_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_is_ok_when_database_is_reachable(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_is_503_when_database_is_unreachable(
    client_without_database: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    response = client_without_database.get("/health")

    assert response.status_code == 503
    # The exact body: no connection details
    assert response.json() == {"status": "error"}
    assert "database unreachable" in caplog.text
