# Perch FastAPI Backend

FastAPI rebuild of the Express backend in `../express`. It keeps the same API shape for study while using Python-native patterns: `APIRouter`, dependency injection, Pydantic v2 schemas, async SQLAlchemy 2.0, Alembic, pytest, and Ruff.

## Quick Start

```powershell
cd FastAPI
uv sync
Copy-Item .env.example .env.development.local
uv run alembic upgrade head
uv run fastapi dev
```

The app runs at `http://127.0.0.1:8000`.

## Study Docs

- [concepts.md](concepts.md) explains the FastAPI mental model and maps it to Express.
- [explanations_fastapi.md](explanations_fastapi.md) walks through this codebase file by file.

If `uv` is not installed, use the standard library venv flow:

```powershell
cd FastAPI
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env.development.local
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m fastapi dev
```

## API Surface

```text
GET    /
GET    /health
GET    /ready
GET    /v1
GET    /v1/people

POST   /v1/auth/register
POST   /v1/auth/login
POST   /v1/auth/refresh
POST   /v1/auth/logout
GET    /v1/auth/me

GET    /v1/tasks
POST   /v1/tasks
PATCH  /v1/tasks/{id}
DELETE /v1/tasks/{id}
```

## PostgreSQL

The default `.env.example` uses SQLite so the project is easy to start. To use Postgres, set:

```text
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/perch_fastapi
```

Then run:

```powershell
uv run alembic upgrade head
```

## Tests

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

With the local venv fallback:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

The test suite uses an in-memory SQLite database and overrides the FastAPI DB dependency, so it does not require Docker.
