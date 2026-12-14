from httpx import AsyncClient

from src.main import app


async def test_validation_errors_match_their_documentation(client: AsyncClient) -> None:
    response = await client.get("/items/not-a-number")

    assert response.status_code == 422
    schemas = app.openapi()["components"]["schemas"]
    assert set(response.json()["detail"][0]) == set(schemas["ValidationErrorDetail"]["properties"])


def test_every_endpoint_documents_our_validation_error() -> None:
    schema = app.openapi()

    for path in schema["paths"].values():
        for operation in path.values():
            content = operation["responses"]["422"]["content"]["application/json"]
            assert content["schema"] == {"$ref": "#/components/schemas/ValidationErrorResponse"}
    # FastAPI's own model, which mentions the submitted value
    assert "HTTPValidationError" not in schema["components"]["schemas"]
