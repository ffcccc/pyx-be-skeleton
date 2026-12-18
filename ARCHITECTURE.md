# Architecture

## Architecture style

The backend is a **modular monolith**. Business capabilities live under
`app/features/<feature>`; the REST API is an adapter over feature application
services. The planned inbound MCP interface will be a second adapter over those
same services, not a second implementation of business rules.

## Feature-oriented structure

A feature owns its:
- HTTP router where applicable
- Pydantic schemas
- business/application service
- SQLAlchemy model where appropriate
- repository boundary

Cross-cutting concerns belong in `app/core`, while database and other technical
adapters belong in `app/infrastructure`.

Current features include authentication, users, organizations, memberships and
items. The organization feature owns tenant membership and organization lifecycle;
the item feature scopes its persistence operations by organization.

## Dependency rule

```text
REST router / future MCP tool adapter
  -> application service
      -> repository
          -> SQLAlchemy
```

Routers and protocol adapters translate transport concerns. Services implement
business operations. Repositories perform persistence operations and never commit.

## Multi-tenancy

The tenant boundary is an organization. A user may have multiple active
memberships. Registration bootstraps a personal workspace; additional organizations
can be created through the organization API.

Tenant-scoped requests resolve an immutable `TenantContext` from the authenticated
user and a verified membership. The optional `X-Organization-ID` header selects
the organization; it is not trusted by itself. If a user has multiple active
memberships, the header is required. Missing, inactive or unauthorized memberships
are rejected.

Tenant-owned repositories must receive an explicit organization ID and include it
in reads, updates and deletes. The item feature additionally preserves owner
scoping. A tenant ID supplied in a request body or tool argument must never
override the authenticated execution context.

The initial membership role is deliberately simple. Normalized role/permission
policies and integration identities remain follow-on P0 work; do not interpret the
current role string as a complete authorization framework.

## Database portability

SQLite and PostgreSQL are supported through SQLAlchemy and Alembic.

- SQLite is the default for local development, isolated tests and lightweight
  single-node deployments.
- PostgreSQL is the preferred choice for production and serious multi-user
  deployments.
- Feature/application services should use portable SQLAlchemy operations.
- Migrations should be exercised on both dialects; any dialect-specific behavior
  must be explicit and tested.
- Schema creation and upgrades are managed by Alembic, not application startup.

## Transactions

Repositories never call `commit()`. The application service owns the transaction
for a use case:

```text
service
  -> repository.create()
  -> repository.create()
  -> db.commit()
```

This allows multiple writes to share one atomic transaction. For larger workflows,
the same boundary can evolve into an explicit Unit of Work.

## Authorization

Authentication establishes who is calling. Tenant resolution verifies the
caller's active membership in the selected organization. Authorization policies
then determine what the caller may do in that organization.

Do not treat a user's global role as a tenant role. Future MCP app-only and
user-delegated identities must remain distinct, and every MCP invocation must
re-check permissions even if a tool was omitted from discovery.

## Adding a feature

Create:

```text
app/features/orders/
├── models.py
├── repository.py
├── router.py
├── schemas.py
└── service.py
```

Then register its router in `app/api/router.py`. Avoid importing another
feature's SQLAlchemy internals directly. Prefer an explicit service interface for
cross-feature collaboration.

## Inbound MCP direction

The planned MCP server will live under `app/integrations/mcp`. It will:
- authenticate external clients and resolve integration/tenant context;
- expose an explicit, permission-filtered tool registry;
- call the same application services as REST;
- audit tool execution and independently authorize every invocation.

Shared MCP hosting is the default. Selected tenants may later use dedicated MCP
processes while reusing the same application services and tool contracts.

## Evolution path

1. Complete normalized roles/permissions and integration identity foundations.
2. Add the inbound MCP server and OAuth-protected Streamable HTTP transport.
3. Add execution audit, rate limits and observability.
4. Add background jobs and a transactional outbox when real workflows require them.
5. Add dedicated MCP deployment and stronger isolation only for tenants that need it.
6. Split services only when scaling, ownership or isolation requirements justify it.
