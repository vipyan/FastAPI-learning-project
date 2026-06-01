# FastAPI Backend - Complete Walkthrough

This file explains the FastAPI backend file by file. It is meant to be read beside the code.

The implementation mirrors the Express backend but uses FastAPI-native patterns:

- `APIRouter` instead of `express.Router()`
- Pydantic instead of Zod
- dependencies instead of request-mutating middleware
- SQLAlchemy instead of Sequelize
- Alembic migrations instead of schema sync
- pytest/httpx instead of Jest/Supertest

## Project structure

```text
FastAPI/
  app/
    main.py
    schemas.py
    api/
      v1/router.py
    core/
      config.py
      errors.py
      logging.py
      middleware.py
    db/
      base.py
      session.py
      models/
        user.py
        refresh_session.py
        task.py
        person.py
    features/
      auth/
        router.py
        schemas.py
        service.py
        tokens.py
        dependencies.py
      tasks/
        router.py
        schemas.py
        service.py
      people/
        router.py
        schemas.py
        service.py
      health/
        router.py
  alembic/
    env.py
    versions/0001_initial.py
  tests/
    conftest.py
    helpers.py
    api/
```

The main rule:

```text
router = HTTP boundary
schema = input/output shape
service = business rules
model = database row
dependency = reusable request-time resource
```

## How a request flows through the app

Example: `POST /v1/tasks`

```text
1. Uvicorn receives HTTP request.
2. FastAPI app receives the ASGI scope.
3. Middleware adds request ID, checks rate limit, prepares headers.
4. Router matches POST /v1/tasks.
5. FastAPI validates body as TaskCreate.
6. CurrentUser dependency verifies Authorization header.
7. DbSession dependency provides AsyncSession.
8. Route calls tasks service.
9. Service writes to database and commits.
10. Response model serializes output.
11. Middleware adds X-Request-ID and security headers.
12. Client receives JSON.
```

## 1. `app/main.py` - application bootstrap

This file creates and exports the FastAPI app.

Important pieces:

```py
def create_app() -> FastAPI:
    configure_logging(settings)
    app = FastAPI(...)
    install_middlewares(app, settings)
    install_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(v1_router)
    return app
```

This is equivalent to Express `createApp()`.

Why it matters:

- `main.py` is the composition root.
- It wires the app together.
- It does not contain feature logic.
- Tests can create a fresh app.

The lifespan function:

```py
@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await dispose_engine()
```

This is FastAPI's startup/shutdown lifecycle. Here it disposes the SQLAlchemy engine when the app shuts down.

## 2. `app/core/config.py` - validated settings

This file defines environment configuration with Pydantic Settings.

Key class:

```py
class Settings(BaseSettings):
    app_env: Literal["development", "test", "production"]
    database_url: str
    jwt_secret: str
    access_token_expires_in: str
    refresh_token_days: int
```

Why this is better than reading `os.environ` everywhere:

- one source of truth
- type conversion
- defaults
- validation
- autocomplete
- clearer startup failures

The loader:

```py
Settings(_env_file=(project_root / ".env", project_root / f".env.{app_env}.local"))
```

This supports files like:

```text
.env.development.local
.env.test.local
```

## 3. `app/core/logging.py` - structured logging

This project uses Python's standard `logging` module with a JSON formatter.

Important idea:

```py
logger.info("user registered", extra={"userId": user.id})
```

In production, structured logs are easier to query than plain text logs.

Good log fields:

- request ID
- user ID
- method
- path
- status code
- operation name

Bad log fields:

- passwords
- refresh tokens
- access tokens
- raw secrets

## 4. `app/core/errors.py` - global error model

This file defines custom exception classes:

```py
BadRequestError
UnauthorizedError
ForbiddenError
NotFoundError
ConflictError
TooManyRequestsError
```

Services raise these errors:

```py
raise NotFoundError("Task not found")
```

Exception handlers convert them into responses:

```json
{
  "message": "Task not found",
  "requestId": "..."
}
```

This replaces Express error middleware.

Important handlers:

- `app_error_handler` handles known application errors.
- `validation_exception_handler` turns Pydantic validation into `400`.
- `http_exception_handler` turns unknown routes into Express-style `404`.
- `unhandled_exception_handler` hides raw internal errors.

Why validation is `400` instead of FastAPI's default `422`:

The Express backend returned `400` for invalid requests. This project keeps that contract for comparison.

## 5. `app/core/middleware.py` - cross-cutting request behavior

This file installs:

- CORS
- request ID
- in-memory rate limiter
- security headers

Request ID behavior:

```text
incoming X-Request-ID <= 128 chars
  -> reuse it
otherwise
  -> generate UUID
```

The ID is stored on:

```py
request.state.request_id
```

and echoed as:

```text
X-Request-ID
```

Production note:

The in-memory rate limiter is good for study and local development. In production, use Redis or another shared store, because multiple app processes would otherwise have separate rate-limit memory.

## 6. `app/schemas.py` - shared response envelopes

The Express backend often returns:

```json
{
  "data": {}
}
```

This project keeps that pattern:

```py
class DataEnvelope[T](BaseModel):
    data: T
```

So routes can say:

```py
response_model=DataEnvelope[list[TaskOut]]
```

This tells FastAPI exactly what the API returns.

## 7. `app/api/v1/router.py` - API version composition

This file creates the `/v1` API.

```py
router = APIRouter(prefix="/v1")
router.include_router(auth_router)
router.include_router(people_router)
router.include_router(tasks_router)
```

It also defines:

```text
GET /v1
```

This mirrors the Express `v1.router.ts`.

## 8. `app/features/health/router.py` - health and readiness

Routes:

```text
GET /health
GET /ready
```

Difference:

- `/health` checks that the process can respond.
- `/ready` checks that the database can respond.

This matters in container/orchestrator environments:

- liveness failure means restart the process
- readiness failure means stop routing traffic to this instance

## 9. `app/db/base.py` - SQLAlchemy base classes

This file defines:

```py
class Base(DeclarativeBase):
    metadata = convention_metadata
```

Every model inherits from `Base`.

It also defines:

```py
class TimestampMixin:
    created_at
    updated_at
```

The naming convention is important for Alembic. It gives predictable names to indexes, foreign keys, and constraints.

## 10. `app/db/session.py` - database engine and session dependency

Key objects:

```py
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

The dependency:

```py
async def get_db_session():
    async with AsyncSessionLocal() as session:
        yield session
```

Routes do not create sessions directly. They ask for:

```py
db: DbSession
```

This is a typed alias:

```py
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
```

## 11. Database models

Models live in `app/db/models`.

### `user.py`

Represents application accounts:

```text
id
email
password_hash
created_at
updated_at
```

Email is unique and indexed.

### `refresh_session.py`

Represents server-side refresh-token state:

```text
id
user_id
token_hash
expires_at
revoked_at
replaced_by_session_id
```

The database never stores the raw refresh token.

### `task.py`

Represents user-owned tasks:

```text
id
user_id
title
description
completed
```

Tasks have a foreign key to users. Deleting a user deletes their tasks.

### `person.py`

Simple sample model matching the Express sample endpoint.

## 12. `alembic/env.py` - migration environment

Alembic needs to know:

- where the DB is
- what metadata describes your models
- how to connect

This file imports:

```py
from app.db.base import Base
from app.db import models
```

Importing `models` ensures SQLAlchemy knows all tables before Alembic compares metadata.

## 13. `alembic/versions/0001_initial.py` - initial schema

This migration creates:

- `people`
- `users`
- `refresh_sessions`
- `tasks`

Run it with:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

This is the production-safe alternative to "sync the DB from models".

## 14. Auth feature overview

Files:

```text
app/features/auth/router.py
app/features/auth/schemas.py
app/features/auth/service.py
app/features/auth/tokens.py
app/features/auth/dependencies.py
```

Route list:

```text
POST /v1/auth/register
POST /v1/auth/login
POST /v1/auth/refresh
POST /v1/auth/logout
GET  /v1/auth/me
```

Layer responsibilities:

```text
router.py       HTTP details: status codes, cookies, response envelope
schemas.py      input/output validation
service.py      business rules
tokens.py       JWT, password hashing, refresh-token helpers
dependencies.py current-user and auth rate-limit dependencies
```

## 15. `auth/schemas.py` - auth validation and safe output

Input:

```py
class CredentialsIn(BaseModel):
    email: str
    password: str
```

Validation:

- trims email
- lowercases email
- validates email format
- requires password length >= 8

Safe output:

```py
class SafeUser(BaseModel):
    id: int
    email: EmailStr
```

This prevents `password_hash` from leaking.

## 16. `auth/tokens.py` - password, JWT, refresh-token helpers

Password helpers:

```py
hash_password(...)
compare_password(...)
```

JWT helpers:

```py
sign_access_token(user_id)
verify_access_token(token)
```

Refresh helpers:

```py
generate_refresh_token()
hash_refresh_token(token)
create_refresh_session(db, user_id)
find_refresh_session(db, token)
revoke_refresh_session(session)
revoke_all_refresh_sessions_for_user(db, user_id)
```

Cookie helpers:

```py
set_refresh_cookie(response, token)
clear_refresh_cookie(response)
```

Cookie settings:

```text
httpOnly = true
sameSite = lax
secure = true only in production
path = /v1/auth
```

## 17. `auth/service.py` - auth business rules

### Register

```text
check duplicate email
hash password
create user
create refresh session
commit
return access token + refresh token
```

### Login

```text
find user by email
compare password
generic error on failure
create refresh session
return access token + refresh token
```

The error is generic:

```text
Invalid email or password
```

That avoids leaking which emails are registered.

### Refresh

```text
read refresh token
find hashed token
reject missing/unknown/revoked/expired token
load user
create replacement session
revoke old session
return new access token + new refresh token
```

### Logout

```text
find refresh session from cookie
revoke it if active
clear cookie
```

## 18. `auth/dependencies.py` - authentication dependency

This replaces Express auth middleware.

```py
async def get_current_user(...) -> User:
    ...
```

It:

1. Reads `Authorization: Bearer <token>`.
2. Verifies the JWT.
3. Loads the user from the database.
4. Returns the user.

Protected routes declare:

```py
current_user: CurrentUser
```

The handler only runs if authentication succeeds.

## 19. `auth/router.py` - auth HTTP layer

This file handles HTTP-specific things:

- status codes
- cookies
- response envelopes
- rate-limit dependencies

Example:

```py
@router.post("/register", status_code=201)
async def register(payload, response, db):
    result = await service.register(db, payload)
    set_refresh_cookie(response, result.refresh_token)
    return {"data": to_auth_response(...)}
```

Notice what is not here:

- password hashing details
- SQL queries
- refresh-token hashing
- reuse detection logic

Those belong in service/token modules.

## 20. Tasks feature overview

Files:

```text
app/features/tasks/router.py
app/features/tasks/schemas.py
app/features/tasks/service.py
```

Routes:

```text
GET    /v1/tasks
POST   /v1/tasks
PATCH  /v1/tasks/{id}
DELETE /v1/tasks/{id}
```

Every task endpoint requires `CurrentUser`.

## 21. `tasks/schemas.py` - task validation

`TaskCreate`:

- trims title
- rejects blank title
- converts blank description to `None`

`TaskOut`:

- exposes `userId` alias for `user_id`
- hides timestamp fields

This keeps the JSON contract close to the Express backend.

## 22. `tasks/service.py` - user-scoped task logic

Every function receives `user_id`.

Example:

```py
select(Task).where(Task.id == task_id, Task.user_id == user_id)
```

This is resource-based authorization.

The service never fetches a task by ID alone. That prevents one user from toggling or deleting another user's task.

## 23. `tasks/router.py` - task HTTP layer

The route:

```py
@router.patch("/{id}")
async def toggle_task(id: Annotated[int, Path(gt=0)], current_user: CurrentUser, db: DbSession):
```

FastAPI validates:

- `id` must be an integer
- `id` must be greater than 0
- current user must exist
- DB session must be available

Then the service handles the actual update.

## 24. People feature

This is intentionally simple.

Route:

```text
GET /v1/people
```

Service:

```py
select(Person).order_by(Person.id.asc())
```

This is a good first feature to study because it avoids auth and mutation.

## 25. Tests

Test setup lives in `tests/conftest.py`.

Important pieces:

```py
engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
await connection.run_sync(Base.metadata.create_all)
```

This creates an in-memory database.

Dependency override:

```py
app.dependency_overrides[get_db_session] = override_db_session
```

That is why tests do not need a real Postgres server.

HTTP client:

```py
AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
```

This calls the ASGI app in memory. No network port is opened.

## 26. What the tests cover

Current API tests cover:

- root response
- request ID echo
- 404 shape
- `/v1` root
- health/readiness
- empty people list
- registration
- validation
- login failure
- `/me`
- refresh-token rotation
- logout
- tasks require auth
- task ownership
- task input normalization
- task toggle/delete

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## 27. Development commands

Create environment:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Run tests:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Run lint:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
```

Check formatting:

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
```

Apply migrations:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Run dev server:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

## 28. Express to FastAPI mapping

| Concept | Express file | FastAPI file |
| --- | --- | --- |
| App factory | `src/app.ts` | `app/main.py` |
| Server bootstrap | `src/server.ts` | FastAPI CLI / Uvicorn |
| Env validation | `src/config/env.ts` | `app/core/config.py` |
| Request ID | `src/lib/request-id.ts` | `app/core/middleware.py` |
| Error classes | `src/lib/errors.ts` | `app/core/errors.py` |
| Error handler | `src/middlewares/error-handler.ts` | exception handlers |
| Rate limit | `src/middlewares/rate-limit.ts` | `app/core/middleware.py`, `auth/dependencies.py` |
| v1 router | `src/routes/v1.router.ts` | `app/api/v1/router.py` |
| Sequelize models | `src/database/models` | `app/db/models` |
| Sequelize instance | `src/database/index.ts` | `app/db/session.py` |
| Auth routes | `features/auth/auth.routes.ts` | `features/auth/router.py` |
| Auth service | `features/auth/auth.service.ts` | `features/auth/service.py` |
| Token service | `features/auth/token.service.ts` | `features/auth/tokens.py` |
| Auth middleware | `features/auth/authenticate.middleware.ts` | `features/auth/dependencies.py` |
| Task routes | `features/tasks/tasks.routes.ts` | `features/tasks/router.py` |
| Task service | `features/tasks/tasks.service.ts` | `features/tasks/service.py` |
| Zod schemas | `*.validation.ts` | `schemas.py` |
| Jest/Supertest | `test/` | `tests/` with pytest/httpx |

## 29. Things to change next for practice

1. Add pagination to `GET /v1/tasks`.
2. Add `PATCH /v1/tasks/{id}/title`.
3. Add `completed` filtering: `/v1/tasks?completed=true`.
4. Add role-based authorization.
5. Add a user profile table.
6. Replace in-memory rate limiting with Redis.
7. Add Dockerfile and production startup command.
8. Add Postgres integration tests.
9. Add OpenAPI tags and examples.
10. Add service-level unit tests with a real test database session.

## 30. Review checklist

You understand this project when you can answer:

- What creates the app?
- What runs the app?
- Where are routes registered?
- How does a route get a DB session?
- How does a route get the current user?
- Where does request validation happen?
- Where does response filtering happen?
- Where are business rules enforced?
- Where are cookies set?
- Why are refresh tokens hashed?
- Why do task queries include `user_id`?
- Why do tests override `get_db_session`?
- What does Alembic do that `create_all()` does not?

## Final mental model

FastAPI routes are small typed boundaries. Dependencies supply shared request resources. Services enforce business rules. SQLAlchemy models represent database rows. Pydantic schemas represent API contracts. Alembic versions the schema. Pytest proves the behavior.

Keep those boundaries clear and the backend stays easy to reason about.
