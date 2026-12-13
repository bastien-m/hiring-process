import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Response, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import select

from app.db import SessionDep, get_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Fails at startup if the configuration is invalid, but does not need the database to be up
    engine = get_engine()
    yield
    engine.dispose()


app = FastAPI(title="Hiring-API", lifespan=lifespan)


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
def health(session: SessionDep, response: Response) -> Health:
    try:
        session.exec(select(1)).one()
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
