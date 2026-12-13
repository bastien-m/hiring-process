default:
    @just --list

dev:
    cd backend && uv run fastapi dev

# lint, format, type
check: 
    cd backend && uv run ruff check . 
    cd backend && uv run ruff format --check .
    cd backend && uv run mypy app

fix:
    cd backend && uv run ruff check --fix .
    cd backend && uv run ruff format .

test *args:
    cd backend && uv run pytest {{args}}

# Install dependencies
sync:
    cd backend && uv sync