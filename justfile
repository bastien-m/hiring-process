default:
    @just --list

# Start the API locally, with cookies that work without https
dev:
    cd backend && AUTH_SECURE_COOKIE=false uv run fastapi dev

# lint, format, type
check: 
    cd backend && uv run ruff check . 
    cd backend && uv run ruff format --check .
    cd backend && uv run mypy src

fix:
    cd backend && uv run ruff check --fix .
    cd backend && uv run ruff format .

test *args:
    cd backend && uv run pytest {{args}}

# Install dependencies
sync:
    cd backend && uv sync

# Apply all pending database migrations
migrate:
    cd backend && uv run alembic upgrade head

# Generate a migration from the models, e.g. just migration "add job offer"
migration message:
    cd backend && uv run alembic revision --autogenerate -m {{quote(message)}}
