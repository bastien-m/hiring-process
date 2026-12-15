---
name: backend-conventions
description: Conventions for the hiring-process backend (FastAPI, SQLModel, Postgres) - project structure by domain, routes, dependencies, models, database naming, migrations, settings, background tasks, tests. Use before writing, reviewing or planning backend code in this repo, including when describing the approach in a spec card.
---

# Backend conventions

How backend code is organised and written in this project. Based on https://github.com/zhanymkanov/fastapi-best-practices (read in December 2026), a widely used community guide, and applied to our stack: **async** SQLModel on Postgres.

When sources disagree, the order is: the Trello card, the official FastAPI documentation for the installed version (and the `fastapi` skill), the repository above, then this file. Where this file departs from the repository, the reason is in the last section. Some of its examples predate current FastAPI, so follow the principle rather than copying the code.

## Structure: by domain

One package per business domain in `backend/src/`, not one folder per file type:

```
src/
├── main.py            # creates the app, includes the routers
├── config.py          # global settings
├── database.py        # async engine and SessionDep
└── <domain>/          # e.g. candidates, job_offers
    ├── router.py        # endpoints, as thin as possible
    ├── service.py       # business logic and queries
    ├── models.py        # tables (SQLModel, table=True)
    ├── schemas.py       # request and response models
    ├── dependencies.py  # loading and checking what a route needs
    └── exceptions.py    # errors of the domain
```

- Create only the files the domain needs. Add `config.py`, `constants.py` or `utils.py` when there is something to put in them.
- Tests follow the same layout: `tests/<domain>/`.
- Between domains, import the module under an explicit name (`from src.candidates import service as candidates_service`), never `*`.

## Routes

- Use `async def` for routes that use the database, and `await` every session call.
- Never block inside `async def`: it freezes the whole API. With a library that has no async version, use a `def` route, or Asyncer if the route also has to await something.
- CPU-heavy work goes in neither: it needs a separate worker process.
- Keep URLs resource-oriented, and use the same path parameter name for the same thing everywhere (`candidate_id`), so that dependencies can be shared.
- Document what the return type doesn't say: success status code, and `responses` for expected errors.
- Don't catch `Exception` around a route body. Catch the specific error.

## Dependencies

- Use them to validate against the database, not only to inject objects. A dependency loads the resource, raises if it is missing or not allowed, and returns it. Routes then receive a valid object, and the check is written and tested once.
- Chain small dependencies rather than writing a big one (candidate exists → candidate belongs to this recruiter). A dependency used several times in a request runs only once.
- Declare them as `Annotated` aliases (`CandidateDep`), not as default values.
- `async def` by default, including for small ones that do no I/O: a `def` dependency runs in a thread. Use `def` only if it blocks.

## Models

- Separate table models from what the API receives and returns. Never return a table model directly: a column added later would leak.
- API schemas inherit from one shared base model, which writes datetimes in a single format with an explicit timezone. It doesn't exist yet: create it in `src/schemas.py` with the first domain that needs a schema. Table models don't use it.
- Put validation in the types: `Field` limits, `EmailStr`, `StrEnum`...
- Don't combine a constraint with a contradictory default (`Field(ge=18, default=None)`). A field is either required or explicitly optional.
- The message of a `ValueError` raised in a validator of a request model is sent to the client. Write it for them, with nothing internal in it.
- Store and return datetimes with a timezone.

## Database

- Names in `snake_case`, tables in the singular (`candidate`, `job_offer`). SQLModel's default is the class name in lowercase without separators (`joboffer`), so set `__tablename__` for names of several words, followed by `# pyright: ignore[reportAssignmentType]`: VS Code wrongly reports an error there.
- Prefix tables that belong together (`interview`, `interview_feedback`).
- `_at` suffix for datetimes, `_date` for dates.
- Same name for the same foreign key in every table.
- Constraint and index names follow the Postgres style (`candidate_email_key`), through the naming convention set in `src/__init__.py`. Check constraints need an explicit name.
- Load related objects explicitly in the query (`selectinload`, or a join). Reading a relationship that isn't loaded triggers a query, which fails with an async session.
- Let Postgres do joins, filters, sorting and aggregation instead of loading rows and processing them in Python. Avoid one query per row.

## Migrations

- One migration per change, with a message that describes it (`add job offer status`). It becomes the file name, after the date: `2026-12-13_add_job_offer_status.py`. Don't reuse a message on the same day: the file names would collide.
- Fixed content: the structure must not depend on data or on application code that may change.
- Reversible: write a working `downgrade`, and try it. Review what autogenerate produced before committing.
- Import each new `models.py` in `migrations/env.py`, or its tables are not seen.

## Settings

Global settings stay in `src/config.py`. When a domain has its own, give it a `BaseSettings` class in its `config.py` with an environment prefix, read through a cached function like `get_settings`, not an instance created on import.

## Background work

`BackgroundTasks` run in the API process after the response, with no retry: a restart loses them. Use them only for short work that can be lost. Anything that must happen, takes long or is scheduled needs a real task queue, which is a decision for a spec. A task opens its own session rather than reusing the request's.

## Tests

- Test against the real test database, through the fixtures in `tests/conftest.py`. Don't mock the database.
- Replace external services and authentication with `app.dependency_overrides`, not by patching internals.
- Tests that call the API or the database are `async def` and use the `client` (HTTPX `AsyncClient`) and `session` fixtures. They need no marker: `anyio_mode` is `auto`. Tests that run Alembic commands stay `def`, because Alembic starts its own event loop.

## Authentication

Every endpoint requires a signed-in user, unless the card says it is public. Protect the whole router rather than each route, so that a new route can't be forgotten:

```python
from src.auth.dependencies import NOT_AUTHENTICATED_RESPONSE, CurrentUserDep

router = APIRouter(
    prefix="/candidates",
    tags=["candidates"],
    dependencies=[CurrentUserDep],
    responses=NOT_AUTHENTICATED_RESPONSE,
)
```

- A route that needs the user also takes `user: CurrentUserDep` as a parameter. The check still runs only once per request.
- `NOT_AUTHENTICATED_RESPONSE` only documents the `401`. `CurrentUserDep` is what protects.
- In a router that mixes public and protected routes, like the one of `auth`, put both on the protected routes instead.
- Test that a protected router refuses a request without a token.
- For JWT, use PyJWT. `python-jose` is unmaintained.

## Where we differ from the repository

Only where the official documentation, or the `fastapi` skill, says otherwise:

| Recommendation in the repository | Here |
| --- | --- |
| Settings object created on import | Cached function, as in the FastAPI documentation, so tests can change the configuration first |
| `run_in_threadpool` for sync libraries | A `def` route, or Asyncer as the `fastapi` skill recommends |
| `Depends()` as a default value, `pytest.mark.asyncio` | `Annotated` and AnyIO, as in the FastAPI documentation |

Worth doing later, through its own card: hiding the API docs outside development.
