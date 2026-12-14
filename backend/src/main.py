import logging
from typing import Literal

from fastapi import FastAPI, Response, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import select

from src.database import SessionDep
from src.exceptions import validation_error_handler
from src.schemas import ValidationErrorResponse
from src.users.router import router as users_router

logger = logging.getLogger(__name__)


app = FastAPI(
    title="Hiring-API",
    # Documents what validation_error_handler returns, on every endpoint
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ValidationErrorResponse, "description": "Invalid request"}
    },
)
app.exception_handler(RequestValidationError)(validation_error_handler)
app.include_router(users_router)


class Health(BaseModel):
    status: Literal["ok", "error"]


class Item(BaseModel):
    name: str
    price: float
    is_offer: bool | None = None


@app.get(
    "/health",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Health, "description": "Database unreachable"}},
)
async def health(session: SessionDep, response: Response) -> Health:
    try:
        (await session.exec(select(1))).one()
    except SQLAlchemyError:
        logger.exception("Health check failed: database unreachable")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Health(status="error")
    return Health(status="ok")


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


@app.put("/items/{item_id}")
def update_item(item_id: int, item: Item):
    return {"item_name": item.name, "item_id": item_id}
