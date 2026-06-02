# Beginner's Guide to FastAPI

This guide is written for someone who is new to backend development and new to FastAPI.

It uses this project as the example:

```text
C:\Users\vipin\OneDrive\Desktop\Folders\dev\Angular andEXPERIMENT\Perch\FastAPI
```

By the end, you should understand:

- what a backend does
- how FastAPI starts
- how routes work
- how to test the API
- how authentication works
- how the database is connected
- how migrations work
- how tests are written
- how to start a FastAPI backend from zero

## 0. Sources checked

These are the official/current docs I checked while writing this guide:

- FastAPI First Steps: https://fastapi.tiangolo.com/tutorial/first-steps/
- FastAPI Bigger Applications: https://fastapi.tiangolo.com/tutorial/bigger-applications/
- FastAPI Dependencies: https://fastapi.tiangolo.com/tutorial/dependencies/
- FastAPI Security with JWT: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- FastAPI Testing: https://fastapi.tiangolo.com/tutorial/testing/
- FastAPI Async Tests: https://fastapi.tiangolo.com/advanced/async-tests/
- FastAPI SQL Databases: https://fastapi.tiangolo.com/tutorial/sql-databases/
- FastAPI Settings: https://fastapi.tiangolo.com/advanced/settings/
- Pydantic Settings: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
- SQLAlchemy async ORM: https://docs.sqlalchemy.org/20/orm/extensions/asyncio.html
- Alembic tutorial: https://alembic.sqlalchemy.org/en/latest/tutorial.html

## 1. What is a backend?

A frontend is what the user sees:

```text
React app
Angular app
mobile app
browser UI
```

A backend is the server that the frontend talks to.

The backend usually does things like:

- receive HTTP requests
- validate input
- read and write database data
- authenticate users
- return JSON responses
- protect private data
- log errors
- run business rules

Example:

```text
User clicks "Create task" in the frontend
  -> frontend sends POST /v1/tasks
  -> backend checks the access token
  -> backend validates task title
  -> backend inserts task into database
  -> backend returns JSON
  -> frontend updates UI
```

## 2. What is FastAPI?

FastAPI is a Python framework for building backend APIs.

The smallest FastAPI app looks like this:

```py
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

The important pieces:

- `FastAPI()` creates the app.
- `@app.get("/")` creates a route.
- `async def root()` is the function that runs when the route is called.
- returning a dictionary creates a JSON response.

This project has a larger app, but the basic idea is still the same.

## 3. What is this project?

This project is a FastAPI version of the Express backend.

It has:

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

It also has:

- database models
- database migrations
- authentication
- refresh tokens
- tests
- error handling
- request IDs
- rate limiting
- beginner study docs

## 4. Folder structure

The important folders:

```text
FastAPI/
  app/
    main.py
    api/
      v1/router.py
    core/
      config.py
      errors.py
      middleware.py
      logging.py
    db/
      session.py
      base.py
      models/
    features/
      auth/
      tasks/
      people/
      health/
  alembic/
  tests/
  pyproject.toml
  README.md
```

Simple explanation:

| Folder/file | Meaning |
| --- | --- |
| `app/main.py` | Creates the FastAPI app |
| `app/api/v1/router.py` | Combines all `/v1` routes |
| `app/features/auth` | Register, login, refresh, logout, current user |
| `app/features/tasks` | Create/list/toggle/delete tasks |
| `app/features/people` | Simple people endpoint |
| `app/features/health` | Health and readiness checks |
| `app/core` | Settings, errors, middleware, logging |
| `app/db` | Database engine, sessions, SQLAlchemy models |
| `alembic` | Database migrations |
| `tests` | Automated tests |
| `pyproject.toml` | Python dependencies and tool config |

## 5. How to run this project

Open PowerShell:

```powershell
cd "C:\Users\vipin\OneDrive\Desktop\Folders\dev\Angular andEXPERIMENT\Perch\FastAPI"
```

Create a virtual environment:

```powershell
py -3.14 -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Copy the example environment file:

```powershell
Copy-Item .env.example .env.development.local
```

Create/update the database:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Start the dev server:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

Open:

```text
http://127.0.0.1:8000
```

You should see:

```json
{"message":"Response from server"}
```

## 6. How to test manually in the browser

FastAPI automatically creates API documentation.

Open:

```text
http://127.0.0.1:8000/docs
```

This page is called Swagger UI.

You can test routes directly from the browser:

1. Click a route.
2. Click "Try it out".
3. Fill in the body or parameters.
4. Click "Execute".
5. Read the response.

Also open:

```text
http://127.0.0.1:8000/redoc
```

That is another generated documentation page.

## 7. How to test with PowerShell

Start the server first:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

Then open another PowerShell window.

Set the base URL:

```powershell
$base = "http://127.0.0.1:8000"
```

Test the root route:

```powershell
Invoke-RestMethod "$base/"
```

Expected:

```json
{
  "message": "Response from server"
}
```

Test health:

```powershell
Invoke-RestMethod "$base/health"
```

Expected:

```json
{
  "status": "ok"
}
```

Test readiness:

```powershell
Invoke-RestMethod "$base/ready"
```

Expected:

```json
{
  "status": "ok"
}
```

## 8. The first route in code

Open:

```text
app/main.py
```

You will see:

```py
@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Response from server"}
```

This means:

- route path is `/`
- HTTP method is `GET`
- function name is `root`
- response is JSON

When you visit:

```text
http://127.0.0.1:8000/
```

FastAPI runs that function.

## 9. What is a route?

A route is a URL plus an HTTP method.

Examples:

```text
GET /health
POST /v1/auth/register
GET /v1/tasks
DELETE /v1/tasks/1
```

HTTP methods:

| Method | Meaning |
| --- | --- |
| `GET` | Read data |
| `POST` | Create something |
| `PATCH` | Update part of something |
| `DELETE` | Delete something |

FastAPI route example:

```py
@router.get("/health")
async def health():
    return {"status": "ok"}
```

## 10. What is JSON?

JSON is the data format most APIs use.

Example request body:

```json
{
  "email": "user@example.com",
  "password": "correct-password"
}
```

Example response:

```json
{
  "data": {
    "user": {
      "id": 1,
      "email": "user@example.com"
    },
    "token": "..."
  }
}
```

Python dictionaries become JSON responses automatically in FastAPI.

## 11. What is Pydantic?

Pydantic validates data.

In this project, request bodies are Pydantic models.

Open:

```text
app/features/auth/schemas.py
```

You will see:

```py
class CredentialsIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
```

This says:

- request body must have `email`
- request body must have `password`
- password must be at least 8 characters

The validators also:

- trim email
- lowercase email
- check email format
- reject short password

If the user sends invalid data, FastAPI stops before the route runs.

## 12. How validation works in this project

Example invalid request:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri "$base/v1/auth/register" `
  -ContentType "application/json" `
  -Body '{"email":"not-an-email","password":"correct-password"}'
```

Expected error:

```json
{
  "message": "Invalid request",
  "requestId": "...",
  "details": {
    "email": ["A valid email is required"]
  }
}
```

The custom error format is created in:

```text
app/core/errors.py
```

FastAPI's default validation status is often `422`, but this project changes it to `400` to match the Express backend style.

## 13. What is authentication?

Authentication means:

```text
Who are you?
```

This project uses:

- email + password for login
- access token for API calls
- refresh token cookie to get a new access token

Basic flow:

```text
register or login
  -> backend returns access token
  -> backend sets refreshToken cookie
  -> frontend sends access token on protected routes
```

Protected route example:

```text
GET /v1/auth/me
```

You cannot call it without a valid access token.

## 14. Register a user

PowerShell:

```powershell
$register = Invoke-WebRequest `
  -Method Post `
  -Uri "$base/v1/auth/register" `
  -ContentType "application/json" `
  -Body '{"email":"user@example.com","password":"correct-password"}' `
  -SessionVariable session
```

Show the response:

```powershell
$register.Content | ConvertFrom-Json
```

You should get:

```json
{
  "data": {
    "user": {
      "id": 1,
      "email": "user@example.com"
    },
    "token": "..."
  }
}
```

Save the access token:

```powershell
$token = ($register.Content | ConvertFrom-Json).data.token
```

Important:

- The access token is in the JSON response.
- The refresh token is stored in an HTTP-only cookie.
- PowerShell stores that cookie in `$session` because of `-SessionVariable session`.

## 15. Register code walkthrough

Route file:

```text
app/features/auth/router.py
```

Route:

```py
@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: CredentialsIn, response: Response, db: DbSession):
    result = await service.register(db, payload)
    set_refresh_cookie(response, result.refresh_token)
    return {"data": to_auth_response(result.user, result.access_token)}
```

What happens:

1. FastAPI reads JSON body.
2. Pydantic validates it as `CredentialsIn`.
3. `DbSession` opens a database session.
4. The route calls `service.register(...)`.
5. The service creates the user.
6. The route sets the refresh cookie.
7. The route returns `{ "data": ... }`.

Service file:

```text
app/features/auth/service.py
```

Service:

```py
async def register(db: AsyncSession, credentials: CredentialsIn) -> AuthBundle:
    existing_user = await db.scalar(select(User).where(User.email == credentials.email))
    if existing_user:
        raise ConflictError("Email is already registered")

    user = User(email=credentials.email, password_hash=await hash_password(credentials.password))
    db.add(user)
    await db.flush()

    _, refresh_token = await create_refresh_session(db, user.id)
    await db.commit()
    await db.refresh(user)
    return _bundle(user, refresh_token)
```

Beginner explanation:

- check if email already exists
- hash password
- create user row
- create refresh-session row
- save to DB
- return user + tokens

## 16. Login

PowerShell:

```powershell
$login = Invoke-WebRequest `
  -Method Post `
  -Uri "$base/v1/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"user@example.com","password":"correct-password"}' `
  -SessionVariable session
```

Save token:

```powershell
$token = ($login.Content | ConvertFrom-Json).data.token
```

Login code:

```text
app/features/auth/service.py
```

Main idea:

```py
user = await db.scalar(select(User).where(User.email == credentials.email))
password_matches = await compare_password(credentials.password, user.password_hash)
```

If the password is wrong, the API returns:

```json
{
  "message": "Invalid email or password"
}
```

The message is generic on purpose. It does not reveal whether the email exists.

## 17. Use authentication on protected routes

Call current-user route:

```powershell
Invoke-RestMethod `
  -Uri "$base/v1/auth/me" `
  -Headers @{ Authorization = "Bearer $token" }
```

Expected:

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

The important header:

```text
Authorization: Bearer <access token>
```

## 18. Authentication code walkthrough

Open:

```text
app/features/auth/dependencies.py
```

Important code:

```py
async def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
```

This dependency:

1. Reads the bearer token from the `Authorization` header.
2. Verifies the JWT.
3. Loads the user from the database.
4. Returns the user.

Routes use it like this:

```py
async def me(current_user: CurrentUser):
```

or:

```py
async def list_tasks(current_user: CurrentUser, db: DbSession):
```

This means:

```text
The route will only run if current_user can be created.
```

That is FastAPI dependency injection.

## 19. What is a JWT access token?

A JWT is a signed string.

This project puts the user ID inside the token:

```json
{
  "userId": 1,
  "exp": "expiration time"
}
```

The token is signed with:

```text
JWT_SECRET
```

Code:

```text
app/features/auth/tokens.py
```

Function:

```py
def sign_access_token(user_id: int) -> str:
```

Verification:

```py
def verify_access_token(token: str) -> int:
```

Important:

- JWTs are signed, not encrypted.
- Do not put secrets in JWT payload.
- Keep access tokens short-lived.
- Use refresh tokens to get new access tokens.

## 20. Refresh token flow

Access tokens expire.

Refresh tokens let the client get a new access token without logging in again.

In this project:

- refresh token is random
- raw refresh token goes into HTTP-only cookie
- database stores only SHA-256 hash
- every refresh rotates the token

Call refresh:

```powershell
$refresh = Invoke-WebRequest `
  -Method Post `
  -Uri "$base/v1/auth/refresh" `
  -WebSession $session
```

Save new access token:

```powershell
$token = ($refresh.Content | ConvertFrom-Json).data.token
```

Code:

```text
app/features/auth/service.py
app/features/auth/tokens.py
```

Main service flow:

```text
find refresh session
reject invalid/revoked/expired session
load user
create replacement refresh session
revoke old session
return new access token
set new cookie
```

## 21. Logout

PowerShell:

```powershell
Invoke-WebRequest `
  -Method Post `
  -Uri "$base/v1/auth/logout" `
  -WebSession $session
```

Expected status:

```text
204 No Content
```

Code:

```text
app/features/auth/router.py
app/features/auth/service.py
```

What happens:

- backend finds refresh session from cookie
- marks it revoked
- clears the browser cookie

## 22. Create a task

You must be logged in first and have `$token`.

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri "$base/v1/tasks" `
  -Headers @{ Authorization = "Bearer $token" } `
  -ContentType "application/json" `
  -Body '{"title":"Learn FastAPI","description":"Build the backend"}'
```

Expected:

```json
{
  "data": {
    "id": 1,
    "userId": 1,
    "title": "Learn FastAPI",
    "description": "Build the backend",
    "completed": false
  }
}
```

## 23. List tasks

```powershell
Invoke-RestMethod `
  -Uri "$base/v1/tasks" `
  -Headers @{ Authorization = "Bearer $token" }
```

Expected:

```json
{
  "data": [
    {
      "id": 1,
      "userId": 1,
      "title": "Learn FastAPI",
      "description": "Build the backend",
      "completed": false
    }
  ]
}
```

## 24. Toggle a task

```powershell
Invoke-RestMethod `
  -Method Patch `
  -Uri "$base/v1/tasks/1" `
  -Headers @{ Authorization = "Bearer $token" }
```

This flips:

```text
completed: false -> true
```

Call it again and it flips back.

## 25. Delete a task

```powershell
Invoke-WebRequest `
  -Method Delete `
  -Uri "$base/v1/tasks/1" `
  -Headers @{ Authorization = "Bearer $token" }
```

Expected status:

```text
204 No Content
```

## 26. Task code walkthrough

Router:

```text
app/features/tasks/router.py
```

Create route:

```py
@router.post("", status_code=status.HTTP_201_CREATED, response_model=DataEnvelope[TaskOut])
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    task = await service.create_task_for_user(db, current_user.id, payload)
    return {"data": task}
```

What each parameter means:

- `payload: TaskCreate` means "validate request body as a task".
- `current_user: CurrentUser` means "must be authenticated".
- `db: DbSession` means "give me a database session".

Service:

```text
app/features/tasks/service.py
```

Create function:

```py
async def create_task_for_user(db: AsyncSession, user_id: int, payload: TaskCreate) -> Task:
```

Why `user_id` is important:

Every task belongs to a user. The service always uses `user_id` so users cannot access other users' tasks.

Example:

```py
select(Task).where(Task.id == task_id, Task.user_id == user_id)
```

That is resource-based authorization.

## 27. What is a database?

A database stores data permanently.

Without a database:

```text
restart server -> data disappears
```

With a database:

```text
restart server -> data remains
```

This project can use:

- SQLite by default
- PostgreSQL if you change `DATABASE_URL`

SQLite is easiest for learning because it is just a file:

```text
perch_fastapi.db
```

PostgreSQL is better for production.

## 28. Where database settings live

Open:

```text
.env.example
```

You will see:

```text
DATABASE_URL=sqlite+aiosqlite:///./perch_fastapi.db
```

This means:

- use SQLite
- use async driver `aiosqlite`
- store the database in `perch_fastapi.db`

Settings are loaded in:

```text
app/core/config.py
```

Important code:

```py
class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./perch_fastapi.db"
```

Pydantic Settings reads environment variables and `.env` files.

## 29. How the database connects in code

Open:

```text
app/db/session.py
```

Important code:

```py
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

Beginner explanation:

- `engine` knows how to connect to the database.
- `AsyncSessionLocal` creates database sessions.
- a session is used to run queries and commits.

Dependency:

```py
async def get_db_session():
    async with AsyncSessionLocal() as session:
        yield session
```

Routes ask for:

```py
db: DbSession
```

FastAPI then gives the route a database session automatically.

## 30. What is SQLAlchemy?

SQLAlchemy is the Python ORM used in this project.

ORM means:

```text
Object Relational Mapper
```

It maps Python classes to database tables.

Example:

```py
class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
```

This means:

```text
Python class Task -> database table tasks
Task.title -> tasks.title column
```

## 31. Database models in this project

Models are in:

```text
app/db/models
```

### User

File:

```text
app/db/models/user.py
```

Stores:

- id
- email
- password_hash
- created_at
- updated_at

### Task

File:

```text
app/db/models/task.py
```

Stores:

- id
- user_id
- title
- description
- completed

### RefreshSession

File:

```text
app/db/models/refresh_session.py
```

Stores:

- user_id
- token_hash
- expires_at
- revoked_at
- replaced_by_session_id

### Person

File:

```text
app/db/models/person.py
```

Simple demo table for:

```text
GET /v1/people
```

## 32. What is Alembic?

Alembic manages database migrations.

A migration is a versioned database schema change.

Example:

```text
create users table
create tasks table
add completed column
rename column
```

This project has:

```text
alembic/versions/0001_initial.py
```

Run migrations:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

That creates the tables.

Why not just create tables automatically every time?

Because production databases need safe, versioned changes. Alembic gives you history and control.

## 33. Connect to PostgreSQL instead of SQLite

If you want PostgreSQL:

1. Install or run PostgreSQL.
2. Create a database.
3. Change `DATABASE_URL`.

Example `.env.development.local`:

```text
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/perch_fastapi
```

Then run:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Explanation:

```text
postgresql+asyncpg://user:password@host:port/database
```

Parts:

| Part | Meaning |
| --- | --- |
| `postgresql+asyncpg` | PostgreSQL with async Python driver |
| `postgres` | username |
| `postgres` | password |
| `localhost` | database server |
| `5432` | PostgreSQL port |
| `perch_fastapi` | database name |

## 34. Test with Swagger UI authentication

Start server:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

Open:

```text
http://127.0.0.1:8000/docs
```

Steps:

1. Open `POST /v1/auth/register`.
2. Click "Try it out".
3. Use:

```json
{
  "email": "docs@example.com",
  "password": "correct-password"
}
```

4. Click "Execute".
5. Copy the `token` from the response.
6. Click "Authorize" near the top of Swagger UI.
7. Paste the token.
8. Call `GET /v1/auth/me`.
9. Call `POST /v1/tasks`.

If the protected routes return `401`, your token is missing, invalid, expired, or not being sent.

## 35. Automated tests

Manual testing is useful, but automated tests prove the backend still works after changes.

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Expected:

```text
17 passed
```

Test files:

```text
tests/api/test_app.py
tests/api/test_health.py
tests/api/test_people.py
tests/api/test_auth.py
tests/api/test_tasks.py
```

## 36. How testing works in code

Open:

```text
tests/conftest.py
```

Important code:

```py
engine = create_async_engine(
    "sqlite+aiosqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
```

This creates an in-memory SQLite database for tests.

Then:

```py
app.dependency_overrides[get_db_session] = override_db_session
```

This tells FastAPI:

```text
During tests, do not use the normal database.
Use the test database session instead.
```

That is a very important FastAPI testing pattern.

The HTTP client:

```py
AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
```

This tests the app without opening a real network port.

## 37. Example test explained

Open:

```text
tests/api/test_auth.py
```

Example:

```py
async def test_register_creates_user_token_and_refresh_cookie(client: AsyncClient) -> None:
    response = await register(client, email="  USER@example.COM  ")

    assert response.status_code == 201
    assert response.json()["data"]["user"] == {"id": 1, "email": "user@example.com"}
```

This proves:

- register endpoint works
- email is trimmed
- email is lowercased
- user is returned safely
- password hash is not leaked

## 38. How to add a new endpoint

Example goal:

```text
GET /v1/ping
```

Open:

```text
app/api/v1/router.py
```

Add:

```py
@router.get("/ping")
async def ping() -> dict[str, str]:
    return {"message": "pong"}
```

Restart server.

Test:

```powershell
Invoke-RestMethod "$base/v1/ping"
```

Expected:

```json
{
  "message": "pong"
}
```

For real features, create a feature folder instead of putting everything in `v1/router.py`.

## 39. How to add a new request body

Example:

```text
POST /v1/echo
```

Create schema:

```py
from pydantic import BaseModel

class EchoIn(BaseModel):
    message: str
```

Route:

```py
@router.post("/echo")
async def echo(payload: EchoIn) -> dict[str, str]:
    return {"message": payload.message}
```

FastAPI will:

- read JSON
- validate it
- create `payload`
- return error if missing

Try invalid body:

```json
{}
```

FastAPI will return a validation error.

## 40. How to add a new database table

High-level steps:

1. Create a model in `app/db/models`.
2. Import it in `app/db/models/__init__.py`.
3. Create schemas.
4. Create service functions.
5. Create router.
6. Include router in `app/api/v1/router.py`.
7. Generate Alembic migration.
8. Run tests.

Example command:

```powershell
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "add notes"
```

Then inspect the generated file before applying it.

Apply:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## 41. How to start a FastAPI project from zero

This is the beginner path.

### Step 1: Create folder

```powershell
mkdir my-fastapi-app
cd my-fastapi-app
```

### Step 2: Create venv

```powershell
py -3.14 -m venv .venv
```

### Step 3: Install FastAPI

```powershell
.\.venv\Scripts\python.exe -m pip install "fastapi[standard]"
```

### Step 4: Create `main.py`

```py
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

### Step 5: Run

```powershell
.\.venv\Scripts\python.exe -m fastapi dev main.py
```

### Step 6: Open docs

```text
http://127.0.0.1:8000/docs
```

### Step 7: Add request body

```py
from pydantic import BaseModel

class ItemIn(BaseModel):
    name: str

@app.post("/items")
async def create_item(item: ItemIn):
    return {"data": item}
```

### Step 8: Add routers

When the app grows, split routes into files using `APIRouter`.

### Step 9: Add database

Install:

```powershell
.\.venv\Scripts\python.exe -m pip install sqlalchemy aiosqlite alembic
```

Then create:

```text
app/db/base.py
app/db/session.py
app/db/models/
```

### Step 10: Add tests

Install:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest httpx
```

Create:

```text
tests/
```

Use `httpx` to call your FastAPI app in tests.

## 42. Common beginner errors

### Server does not start

Check:

```powershell
.\.venv\Scripts\python.exe -m fastapi dev
```

If it says module not found, make sure you are in the `FastAPI` folder.

### Protected route returns 401

You forgot:

```text
Authorization: Bearer <token>
```

or the token expired.

### Database table missing

Run:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### Tests cannot import app

Make sure you run tests from the `FastAPI` folder:

```powershell
cd "C:\Users\vipin\OneDrive\Desktop\Folders\dev\Angular andEXPERIMENT\Perch\FastAPI"
.\.venv\Scripts\python.exe -m pytest
```

### Swagger UI does not keep refresh cookie

For cookie-heavy auth flows, PowerShell or a real frontend gives you more control. Swagger UI is still good for access-token testing.

## 43. What to study in order

Beginner order:

1. `app/main.py`
2. `app/api/v1/router.py`
3. `app/features/health/router.py`
4. `app/features/people/router.py`
5. `app/features/tasks/schemas.py`
6. `app/features/tasks/router.py`
7. `app/features/tasks/service.py`
8. `app/db/session.py`
9. `app/db/models/task.py`
10. `app/features/auth/schemas.py`
11. `app/features/auth/router.py`
12. `app/features/auth/service.py`
13. `app/features/auth/tokens.py`
14. `app/features/auth/dependencies.py`
15. `tests/conftest.py`
16. `tests/api/test_auth.py`
17. `alembic/versions/0001_initial.py`

Do not start with auth. Auth has many moving parts. Start with health and people.

## 44. Quick command cheat sheet

From the `FastAPI` folder:

```powershell
# create venv
py -3.14 -m venv .venv

# install dependencies
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# apply database migrations
.\.venv\Scripts\python.exe -m alembic upgrade head

# start server
.\.venv\Scripts\python.exe -m fastapi dev

# run tests
.\.venv\Scripts\python.exe -m pytest

# lint
.\.venv\Scripts\python.exe -m ruff check .

# format check
.\.venv\Scripts\python.exe -m ruff format --check .
```

## 45. Final mental model

FastAPI backend flow:

```text
request
  -> middleware
  -> router
  -> dependencies
  -> Pydantic validation
  -> service
  -> database
  -> response model
  -> JSON response
```

This project's boundaries:

```text
router.py       = HTTP layer
schemas.py      = input/output shapes
service.py      = business rules
tokens.py       = auth/token helpers
dependencies.py = reusable request requirements
models/         = database tables
session.py      = database connection/session
tests/          = proof the API works
```

If you understand those boundaries, you understand the core of backend development with FastAPI.
