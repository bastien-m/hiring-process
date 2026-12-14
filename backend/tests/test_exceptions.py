from src.main import app


def test_every_endpoint_documents_our_validation_error() -> None:
    schema = app.openapi()

    for path in schema["paths"].values():
        for operation in path.values():
            content = operation["responses"]["422"]["content"]["application/json"]
            assert content["schema"] == {"$ref": "#/components/schemas/ValidationErrorResponse"}
    # FastAPI's own model, which mentions the submitted value
    assert "HTTPValidationError" not in schema["components"]["schemas"]
