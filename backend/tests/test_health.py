import pytest
from httpx import AsyncClient


async def test_health_is_ok_when_database_is_reachable(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_is_503_when_database_is_unreachable(
    client_without_database: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    response = await client_without_database.get("/health")

    assert response.status_code == 503
    # The exact body: no connection details
    assert response.json() == {"status": "error"}
    assert "database unreachable" in caplog.text
