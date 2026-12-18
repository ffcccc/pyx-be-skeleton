# Python Backend Skeleton — Multi-tenant foundation

A feature-oriented FastAPI backend with SQLAlchemy 2.x, Alembic, JWT authentication, tenant-aware organization membership, SQLite development support and PostgreSQL production support.

## Database support

SQLite and PostgreSQL are both supported through SQLAlchemy.

- **SQLite** is the default for local development and remains useful for fast tests and lightweight single-node deployments.
- **PostgreSQL** is the preferred choice for production and serious multi-user deployments, especially where concurrent writes, operational resilience and growth matter.

SQLite is not being removed or treated as a throwaway test-only database. The goal is one application code path and portable migrations for both dialects. PostgreSQL-specific behavior must be explicit and tested.

### SQLite (default)

```bash
cp .env.example .env
# DATABASE_URL=sqlite:///./app.db
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### PostgreSQL

Install/run PostgreSQL and create a database/user, then configure:

```dotenv
ENVIRONMENT=development
DATABASE_URL=postgresql+psycopg://pyx_be:change-me@localhost:5432/pyx_be
```

Run the same migration and application commands:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

For production, configure a strong secret, HTTPS, backups, monitoring and managed PostgreSQL. SQLite in production is disabled by default; an operator can deliberately enable a lightweight/single-node deployment with `ALLOW_SQLITE_IN_PRODUCTION=true`.

## Multi-tenancy and authorization

A user can belong to multiple organizations. Registration creates an initial personal workspace. Tenant-scoped endpoints resolve the active organization from the authenticated user's membership.

Pass `X-Organization-ID` when selecting an organization. If the user has exactly one active organization, it is selected automatically. If the user has multiple memberships, the header is required. The header is only a selector: membership and active status are always verified server-side.

Authorization is organization-scoped. Memberships reference normalized roles; roles grant permissions through `roles`, `permissions` and `role_permissions`. The seeded roles are:

| Role | Permissions |
|---|---|
| owner | items.read, items.create, items.delete, organization.manage |
| admin | items.read, items.create, items.delete, organization.manage |
| member | items.read, items.create |

Application services enforce permissions independently of REST routing. A role in one organization never contributes permissions to another organization. The former global user role is removed; its legacy `admin` value is preserved only as `is_platform_admin`, which does not grant tenant permissions.

Items remain scoped by organization and owner. A record from another organization is not visible even when its numeric ID is known.

## Architecture

```text
app/
├── api/                         # HTTP composition and dependencies
├── core/                        # Configuration, database, security, tenant context, policies
├── features/
│   ├── auth/
│   ├── users/
│   ├── organizations/            # Organizations, memberships, roles and permissions
│   └── items/                    # Tenant-scoped resources
└── models/                       # Shared SQLAlchemy metadata
```

REST routers call feature services. Services own use-case behavior and transaction boundaries; repositories do not commit. Tenant context is resolved from authenticated identity and verified membership, never trusted from an arbitrary body field.

## Run tests and quality checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Set `TEST_DATABASE_URL` to run tests against PostgreSQL. The default test database is an isolated in-memory SQLite database.

## Migrations

```bash
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```

The multi-tenant migration backfills a personal organization and membership for every existing user, then assigns existing items to that organization. The roles/permissions migration converts membership role strings to normalized role references and preserves legacy global admins as platform-admin markers. Back up existing data before applying migrations in production.

## Docker

Development:

```bash
docker compose -f compose.dev.yml up --build
```

For production, provide a PostgreSQL `DATABASE_URL` and secrets through the deployment environment rather than baking them into the image.
