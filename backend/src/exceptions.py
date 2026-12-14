from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.schemas import ValidationErrorDetail, ValidationErrorResponse


async def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    """Like FastAPI's own handler, without the submitted values: they may contain a password."""
    body = ValidationErrorResponse(
        detail=[
            ValidationErrorDetail(type=item["type"], loc=list(item["loc"]), msg=item["msg"]) for item in error.errors()
        ]
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)
