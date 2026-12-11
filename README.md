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
