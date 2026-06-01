# FastAPI Backend - Mental Model for Express + Frontend Devs

This project is a FastAPI version of the Express backend in `../express`.

The goal is not only to make the API work. The goal is to learn how a modern Python backend is structured when it has real concerns: routing, validation, auth, cookies, database sessions, migrations, errors, tests, and operational basics.

## 1. What FastAPI actually is

FastAPI is a web framework for building HTTP APIs in Python.

In Express you usually write:

```ts
app.get("/v1/tasks", async (req, res) => {
  res.json({ data: tasks });
});
```

In FastAPI you write:

```py
@router.get("/tasks")
async def list_tasks() -> dict:
    return {"data": tasks}
```

The decorator registers a route. The function handles the request. FastAPI reads the function signature to decide where values come from:

```py
async def get_task(id: int, db: DbSession, current_user: CurrentUser):
```

That means:

- `id` comes from the path or query.
- `db` comes from a dependency.
- `current_user` comes from another dependency.
- the return value becomes the HTTP response.

FastAPI is built on ASGI, which is Python's async web-server interface. Uvicorn runs the app the way Node runs an Express app.

## 2. The app object

The app is created in `app/main.py`:

```py
def create_app() -> FastAPI:
    app = FastAPI(...)
    install_middlewares(app, settings)
    install_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(v1_router)
    return app
```

This is the FastAPI equivalent of the Express `createApp()` factory.

Why use a factory?

- Tests can create an app instance with dependency overrides.
- Configuration stays centralized.
- Startup and shutdown behavior lives in one place.

The exported app:

```py
app = create_app()
```

is what the FastAPI CLI or Uvicorn imports.

## 3. ASGI and Uvicorn

Express runs on Node's HTTP server.

FastAPI runs on an ASGI server, commonly Uvicorn:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

Mental model:

```text
Browser/Postman
  -> Uvicorn
  -> FastAPI app
  -> middleware
  -> router
  -> dependency resolution
  -> path operation function
  -> response
```

ASGI supports async request handling, WebSockets, streaming, and lifespan events.

## 4. Path operation functions

FastAPI calls route handlers "path operation functions".

Example from `app/features/tasks/router.py`:

```py
@router.post("", status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> dict:
    task = await service.create_task_for_user(db, current_user.id, payload)
    return {"data": task}
```

This one signature tells FastAPI:

- parse request body into `TaskCreate`
- authenticate the caller using `CurrentUser`
- open a DB session using `DbSession`
- serialize the result using the route's response model

In Express, you manually pull values from `req.body`, `req.params`, `req.headers`, and `req.cookies`.

In FastAPI, you express those inputs through typed function parameters.

## 5. APIRouter

`APIRouter` is the FastAPI equivalent of `express.Router()`.

This project uses feature routers:

```text
app/features/auth/router.py
app/features/tasks/router.py
app/features/people/router.py
app/features/health/router.py
```

Then `app/api/v1/router.py` composes them:

```py
router = APIRouter(prefix="/v1")
router.include_router(auth_router)
router.include_router(people_router)
router.include_router(tasks_router)
```

This keeps versioning clean:

```text
/v1/auth/register
/v1/tasks
/v1/people
```

If you later build `/v2`, you can create another router without rewriting the feature modules.

## 6. Pydantic validation

Express uses Zod in this codebase.

FastAPI uses Pydantic models.

Example:

```py
class TaskCreate(BaseModel):
    title: str
    description: str | None = None
```

FastAPI automatically:

- reads JSON body
- validates it
- converts it into a Python object
- returns validation errors if invalid
- generates OpenAPI docs from it

Custom normalization lives in validators:

```py
@field_validator("title", mode="before")
@classmethod
def normalize_title(cls, value: object) -> str:
    ...
```

This replaces code like:

```ts
const input = createTaskSchema.parse(req.body);
```

The difference is that FastAPI performs validation before your handler runs.

## 7. Response models

FastAPI can validate and serialize responses too:

```py
@router.get("", response_model=DataEnvelope[list[TaskOut]])
```

This matters because ORM models contain internal fields you may not want to expose.

For example, the `User` table has:

```text
id
email
password_hash
created_at
updated_at
```

But the API returns:

```json
{
  "data": {
    "user": {
      "id": 1,
      "email": "user@example.com"
    }
  }
}
```

That filtering happens through schemas like `SafeUser`.

## 8. Dependency injection

FastAPI dependency injection is one of the biggest shifts from Express.

In Express, middleware mutates the request:

```ts
req.authUser = user;
next();
```

In FastAPI, dependencies return values:

```py
async def get_current_user(...) -> User:
    ...
    return user
```

Then route handlers ask for that value:

```py
async def list_tasks(current_user: CurrentUser, db: DbSession):
```

This is cleaner because dependencies are explicit in the function signature.

Common dependency uses:

- DB sessions
- authenticated user
- rate limiting
- permissions
- pagination parameters
- external service clients

## 9. Database sessions

This project uses async SQLAlchemy 2.0.

The DB session dependency lives in `app/db/session.py`:

```py
async def get_db_session() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
```

The key idea is `yield`.

FastAPI runs code before `yield` before the route, gives the yielded session to the route, and then runs cleanup after the route finishes.

Mental model:

```text
open session
  -> run route
  -> service uses session
  -> commit/rollback
close session
```

In Express, you often import the Sequelize singleton directly. In FastAPI, explicit session injection makes tests and transactions easier.

## 10. SQLAlchemy models

Models live in `app/db/models`.

Example:

```py
class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
```

This is the SQLAlchemy equivalent of a Sequelize model.

Important SQLAlchemy 2.0 patterns:

- `Mapped[T]` describes the Python type.
- `mapped_column(...)` describes the database column.
- `relationship(...)` describes ORM relationships.
- `select(Model).where(...)` builds queries.
- `await db.execute(...)` runs queries.
- `await db.commit()` persists changes.
- `await db.refresh(model)` reloads generated values.

## 11. Alembic migrations

Express currently uses `sequelize.sync({ force: true })` for schema setup.

This FastAPI project uses Alembic:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Migration file:

```text
alembic/versions/0001_initial.py
```

Why migrations matter:

- You can change schema safely over time.
- Production databases should not be dropped and recreated.
- Every schema change is versioned.
- Rollbacks are possible when written carefully.

Basic commands:

```powershell
# apply all migrations
.\.venv\Scripts\python.exe -m alembic upgrade head

# create a new migration from model changes
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "add column"

# rollback one migration
.\.venv\Scripts\python.exe -m alembic downgrade -1
```

## 12. Middleware

Middleware wraps every request.

This project installs middleware in `app/core/middleware.py`.

It handles:

- request IDs
- CORS
- simple in-memory rate limiting
- security headers

FastAPI middleware shape:

```py
@app.middleware("http")
async def middleware(request: Request, call_next):
    # before route
    response = await call_next(request)
    # after route
    return response
```

Compare Express:

```ts
app.use((req, res, next) => {
  // before
  next();
});
```

In FastAPI, `call_next(request)` is the equivalent of `next()`, but it returns a response.

## 13. Error handling

Express uses final error middleware.

FastAPI uses exception handlers:

```py
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)
```

This project keeps the Express-style error shape:

```json
{
  "message": "Invalid request",
  "requestId": "abc",
  "details": {
    "title": ["Title is required"]
  }
}
```

Services throw domain errors:

```py
raise NotFoundError("Task not found")
```

The global handler translates those into HTTP responses.

## 14. Authentication mental model

The auth model mirrors the Express backend:

```text
register/login
  -> verify credentials
  -> return short-lived access JWT
  -> set long-lived refresh token in HTTP-only cookie

protected route
  -> read Authorization: Bearer <access token>
  -> verify JWT
  -> load user from DB

refresh
  -> read refreshToken cookie
  -> find hashed token in DB
  -> reject revoked/expired tokens
  -> rotate to a new refresh token
```

Important files:

```text
app/features/auth/router.py
app/features/auth/service.py
app/features/auth/tokens.py
app/features/auth/dependencies.py
app/features/auth/schemas.py
```

## 15. Password hashing

This project uses:

```py
PasswordHash.recommended()
```

from `pwdlib[argon2]`.

Passwords are never stored directly. Registration stores:

```text
password_hash
```

Login checks:

```py
await compare_password(credentials.password, user.password_hash)
```

Hashing is run in a worker thread through `anyio.to_thread.run_sync(...)` because password hashing is CPU-heavy.

## 16. Access tokens

Access tokens are JWTs.

This project stores only:

```json
{
  "userId": 123,
  "exp": "..."
}
```

Access tokens are sent in:

```text
Authorization: Bearer <token>
```

They are intentionally short-lived. The database remains the source of truth for whether the user still exists.

## 17. Refresh sessions

Refresh tokens are random strings stored in an HTTP-only cookie.

The raw token goes to the browser:

```text
Set-Cookie: refreshToken=...
```

The database stores only:

```text
sha256(refresh_token)
```

Why?

If the database leaks, attackers do not get usable refresh tokens.

Refresh rotation:

```text
old token used successfully
  -> create replacement session
  -> mark old session revoked
  -> set replacement cookie
```

If a revoked refresh token is reused, the app treats that as suspicious and revokes active sessions for that user.

## 18. Services

Routes should stay thin.

The route layer handles HTTP:

- request body
- status code
- response envelope
- cookies
- dependencies

The service layer handles business rules:

- duplicate email
- invalid credentials
- refresh-token rotation
- task ownership
- task creation/toggle/delete

Example:

```py
async def toggle_task_for_user(db: AsyncSession, user_id: int, task_id: int) -> Task:
    task = await find_task_for_user(db, user_id, task_id)
    task.completed = not task.completed
    await db.commit()
    await db.refresh(task)
    return task
```

The service refuses to query tasks without a `user_id`, so controllers cannot accidentally return another user's data.

## 19. Testing

Tests use:

```text
pytest
httpx.AsyncClient
ASGITransport
in-memory SQLite
FastAPI dependency overrides
```

The important test trick is dependency override:

```py
app.dependency_overrides[get_db_session] = override_db_session
```

That swaps the production DB session with a test DB session.

This is one of FastAPI's strongest testing features.

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## 20. OpenAPI docs

FastAPI generates docs automatically:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/redoc
```

Those docs come from:

- route decorators
- path parameters
- query parameters
- request schemas
- response models
- status codes

This is a major benefit over hand-rolled Express APIs.

## 21. Express vs FastAPI cheat sheet

| Express | FastAPI |
| --- | --- |
| `express()` | `FastAPI()` |
| `express.Router()` | `APIRouter()` |
| `req.body` | Pydantic body model |
| `req.params.id` | function param `id: int` |
| `req.query.page` | function param `page: int = 1` |
| `req.cookies` | `request.cookies` |
| `req.authUser = user` | `current_user: CurrentUser` |
| `next(err)` | `raise AppError(...)` |
| error middleware | exception handlers |
| `sequelize` | SQLAlchemy |
| `sequelize.sync()` | Alembic migrations |
| Supertest | HTTPX ASGITransport |
| Zod | Pydantic |

## 22. Request lifecycle example: POST /v1/tasks

```text
POST /v1/tasks
  -> request ID middleware sets request.state.request_id
  -> API rate limiter checks client IP
  -> FastAPI matches /v1/tasks route
  -> TaskCreate validates JSON body
  -> CurrentUser dependency verifies bearer token
  -> DbSession dependency yields AsyncSession
  -> route calls task service
  -> service inserts row and commits
  -> response model serializes TaskOut
  -> middleware adds X-Request-ID and security headers
```

## 23. Big mental shifts from Express

1. You do less manual parsing.
   FastAPI uses type hints and Pydantic to parse data.

2. Dependencies replace most middleware mutation.
   Instead of changing `req`, dependencies return typed values.

3. Response models are first-class.
   You can validate output, not just input.

4. DB sessions are injected per request.
   This makes testing and rollback behavior cleaner.

5. API docs come for free.
   OpenAPI is generated from the code.

6. Async is explicit.
   Use `async def`, `await`, and async database drivers consistently.

## 24. Study path

1. Run the app.
2. Visit `/docs`.
3. Register a user.
4. Copy the access token.
5. Call `/v1/auth/me`.
6. Create a task.
7. List tasks.
8. Refresh the token and inspect the cookie.
9. Read the tests for the same behavior.
10. Change a schema, create an Alembic migration, and rerun tests.

## TL;DR

FastAPI lets you describe your API through Python types.

Routes say what they need. Dependencies provide shared resources. Pydantic validates input and output. SQLAlchemy handles database work. Alembic tracks schema changes. Tests override dependencies instead of mocking the entire app.

That is the core mental model.
