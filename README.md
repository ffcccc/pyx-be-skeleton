# Python Backend Skeleton — Refactored

A modular FastAPI backend skeleton with feature-oriented organization, typed SQLAlchemy 2.x models, repository boundaries, explicit transaction management, JWT authentication, authorization, Pydantic Settings, Alembic, Docker, and tests.

## Architecture

```text
app/
├── api/
│   ├── router.py                 # API composition/versioning
│   └── dependencies.py           # FastAPI application dependencies
├── core/
│   ├── config.py                 # Typed environment configuration
│   ├── database.py               # Engine/session factory
│   ├── exceptions.py             # Application/domain errors
│   ├── logging.py                # Structured-ish application logging
│   └── security.py               # Password hashing + JWT
├── infrastructure/
│   └── repositories/             # SQLAlchemy persistence adapters
├── features/
│   ├── auth/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── service.py
│   ├── users/
│   │   ├── models.py
│   │   ├── repository.py
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── service.py
│   └── items/
│       ├── models.py
│       ├── repository.py
│       ├── router.py
│       ├── schemas.py
│       └── service.py
├── models/
│   └── base.py                   # Shared ORM base / metadata
└── main.py                       # Application factory + entrypoint
```

The dependency direction is intentionally:

```text
HTTP/router
    ↓
feature service / use case
    ↓
repository interface
    ↓
SQLAlchemy repository
    ↓
database
```

Feature code lives under `app/features/`; cross-cutting concerns stay outside it.

## Important design choices

- API versioning starts at `/api/v1`.
- Services own business operations, not raw CRUD plumbing.
- Repositories do not commit transactions.
- The request/service transaction boundary owns `commit()` / `rollback()`.
- Items are owned by users; authenticated access is therefore also authorization.
- JWT `sub` contains the immutable user ID, not the username.
- Production configuration requires a non-default secret.
- Money uses integer cents rather than floating point.
- SQLAlchemy 2.x typed mappings and `select()` are used.
- Tests override the database dependency and use an isolated SQLite database.
- SQLite is convenient for development; PostgreSQL is the intended production database.

## Quick start

```bash
uv sync
cp .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Try the API in Swagger UI

Run the migrations and start the server as shown above. The database is persistent, so
choose a new username and email if they have already been registered.

1. Open **POST /api/v1/auth/register**, click **Try it out**, and submit:

   ```json
   {
     "username": "alice",
     "email": "alice@example.com",
     "password": "correct horse battery staple"
   }
   ```

   A successful registration returns HTTP 201. Registration is public; no
   authorization is needed.
2. Open **POST /api/v1/auth/login**, click **Try it out**, and submit the same
   username and password as JSON:

   ```json
   {
     "username": "alice",
     "password": "correct horse battery staple"
   }
   ```

   Copy the `access_token` value from the response.
3. Click **Authorize** at the top of the page, paste only the token into the
   bearer authentication value (without `Bearer `), and click **Authorize**.
   Swagger sends the `Authorization: Bearer <token>` header for protected endpoints.
4. Try **GET /api/v1/users/me** to verify authentication. Then open
   **POST /api/v1/items**, click **Try it out**, and submit:

   ```json
   {
     "name": "Book",
     "price_cents": 1999,
     "tax": "22.00"
   }
   ```

   A successful creation returns HTTP 201. Use **GET /api/v1/items** to list
   the signed-in user's items. `price_cents` is an integer; `tax` is optional.

If a protected request returns 401, log in again and replace the token in
**Authorize**. Tokens expire according to `ACCESS_TOKEN_EXPIRE_MINUTES` (30
minutes by default). To switch users, log out in the authorization dialog and
repeat the login and authorization steps.

### Existing databases after the refactor

An older database can cause errors such as `no such column: users.role`, even
when the tests pass: tests use a separate, newly created database. `role` is
assigned by the server, not included in the registration request. The refactor
also changed the items schema, and the current initial migration does not upgrade
the old schema or its Alembic revision.

For a fresh local database, stop the server, then from the project directory:

1. Choose a new SQLite filename that does not already exist. For example, check
   for `refactored_app.db` in PowerShell:

   ```powershell
   Test-Path .\refactored_app.db
   ```

   If it returns `True`, choose another unused filename.
2. Set `DATABASE_URL=sqlite:///./refactored_app.db` in `.env`, using your chosen
   filename. If `DATABASE_URL` is also set as an environment variable, update
   or remove that override; it takes precedence over `.env`.
3. Run `uv run alembic upgrade head`, then restart the server from the same
   project directory. Register again in Swagger.

This leaves the old database untouched and does not transfer its data. If the
old data is needed, back it up and plan a data migration rather than stamping its
revision or applying the initial migration to the old tables.

## Test

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Docker

Development:

```bash
docker compose -f compose.dev.yml up --build
```

Production-style image:

```bash
docker build -t python-backend .
docker run --rm -p 8000:8000 --env-file .env python-backend
```

Before production deployment, use PostgreSQL, a managed secret, HTTPS, a reverse proxy/load balancer, and an appropriate rate-limiting strategy.

## Migration workflow

```bash
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```

Never use `Base.metadata.create_all()` as a production migration mechanism.
