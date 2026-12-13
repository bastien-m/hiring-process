---
name: backend-conventions
description: Conventions for the hiring-process backend (FastAPI, SQLModel, Postgres) - project structure by domain, routes, dependencies, models, database naming, migrations, settings, background tasks, tests. Use before writing, reviewing or planning backend code in this repo, including when describing the approach in a spec card.
---

# Backend conventions

How backend code is organised and written in this project. Selected from https://github.com/zhanymkanov/fastapi-best-practices (read in December 2026) and adapted to our stack, which is **sync** SQLModel on Postgres.

When sources disagree, the order is: the Trello card, the official FastAPI documentation for the installed version (and the `fastapi` skill), this file, then the repository above. Its examples are async and some predate current FastAPI, so don't copy them as they are.

## Structure: by domain

One package per business domain in `backend/app/`, not one folder per file type:

```
app/
├── main.py            # creates the app, includes the routers
├── config.py          # global settings
├── db.py              # engine and SessionDep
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
- Between domains, import the module under an explicit name (`from app.candidates import service as candidates_service`), never `*`.

## Routes

- Use `def` for anything that touches the database or another blocking library: our sessions are sync. An `async def` that blocks freezes the whole API.
- Use `async def` only when everything slow inside is awaited.
- CPU-heavy work goes in neither: it needs a separate worker process.
- Keep URLs resource-oriented, and use the same path parameter name for the same thing everywhere (`candidate_id`), so that dependencies can be shared.
- Document what the return type doesn't say: success status code, and `responses` for expected errors.
- Don't catch `Exception` around a route body. Catch the specific error.

## Dependencies

- Use them to validate against the database, not only to inject objects. A dependency loads the resource, raises if it is missing or not allowed, and returns it. Routes then receive a valid object, and the check is written and tested once.
- Chain small dependencies rather than writing a big one (candidate exists → candidate belongs to this recruiter). A dependency used several times in a request runs only once.
- Declare them as `Annotated` aliases (`CandidateDep`), not as default values.
- `def` if they use the session or block. `async def` for small ones that do no I/O, which avoids a thread.

## Models

- Separate table models from what the API receives and returns. Never return a table model directly: a column added later would leak.
- Put validation in the types: `Field` limits, `EmailStr`, `StrEnum`...
- Don't combine a constraint with a contradictory default (`Field(ge=18, default=None)`). A field is either required or explicitly optional.
- The message of a `ValueError` raised in a validator of a request model is sent to the client. Write it for them, with nothing internal in it.
- Store and return datetimes with a timezone.

## Database

- Names in `snake_case`, tables in the singular (`candidate`, `job_offer`). SQLModel's default is the class name in lowercase without separators (`joboffer`), so set `__tablename__` for names of several words.
- Prefix tables that belong together (`interview`, `interview_feedback`).
- `_at` suffix for datetimes, `_date` for dates.
- Same name for the same foreign key in every table.
- Constraint and index names come from the naming convention set in `app/__init__.py`. Check constraints need an explicit name.
- Let Postgres do joins, filters, sorting and aggregation instead of loading rows and processing them in Python. Avoid one query per row.

## Migrations

- One migration per change, with a message that describes it (`add job offer status`).
- Fixed content: the structure must not depend on data or on application code that may change.
- Reversible: write a working `downgrade`, and try it. Review what autogenerate produced before committing.
- Import each new `models.py` in `migrations/env.py`, or its tables are not seen.

## Settings

Global settings stay in `app/config.py`. When a domain has its own, give it a `BaseSettings` class in its `config.py` with an environment prefix, read through a cached function like `get_settings`, not an instance created on import.

## Background work

`BackgroundTasks` run in the API process after the response, with no retry: a restart loses them. Use them only for short work that can be lost. Anything that must happen, takes long or is scheduled needs a real task queue, which is a decision for a spec. A task opens its own session rather than reusing the request's.

## Tests

- Test against the real test database, through the fixtures in `tests/conftest.py`. Don't mock the database.
- Replace external services and authentication with `app.dependency_overrides`, not by patching internals.
- `TestClient` and normal `def` tests.

## Authentication

For JWT, use PyJWT. `python-jose` is unmaintained.

## Deliberately not followed

| Recommendation in the repository | Here |
| --- | --- |
| Async SQLAlchemy, async test client | Sync, decided in the card that set up the database. Changing this is a project decision, not something to do in passing. |
| `src/` folder, `database.py` | `app/` and `db.py`, already in place |
| Settings object created on import | Cached function, as in the FastAPI documentation, so tests can change the configuration first |
| Custom base model that formats datetimes | Pydantic's ISO 8601 output is enough |
| `run_in_threadpool` for sync libraries | A `def` route, or Asyncer as the `fastapi` skill recommends |
| `<table>_<column>_key` style constraint names | The convention in `app/__init__.py` |

Worth doing later, through its own card: hiding the API docs outside development.
