from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, SerializerFunctionWrapHandler, field_serializer


class ApiModel(BaseModel):
    """Base of everything the API receives and returns. Table models don't use it."""

    # No return type on purpose: it would replace the type of every field in the API documentation
    @field_serializer("*", mode="wrap", when_used="json", check_fields=False)
    def serialize_datetimes_in_utc(self, value: Any, handler: SerializerFunctionWrapHandler):  # type: ignore[no-untyped-def]
        if not isinstance(value, datetime):
            return handler(value)
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class ErrorResponse(ApiModel):
    """The body of the errors raised with HTTPException."""

    detail: str
