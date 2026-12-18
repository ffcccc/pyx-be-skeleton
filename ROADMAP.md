# Implementation Roadmap

This roadmap tracks the evolution of **pyx-be-skeleton** into a reusable, multi-tenant backend platform with an inbound MCP interface and hybrid hosting.

## Product and architecture decisions

- **Application model:** multi-tenant. A user can belong to more than one organization; organization membership is the tenant boundary.
- **MCP role:** inbound. The platform exposes selected application capabilities to external MCP clients.
- **Hosting:** hybrid. Shared hosting is the default; selected integrations/tenants may run in dedicated MCP deployments without forking business logic.
- **Architecture:** modular monolith first. REST and MCP are adapters over the same application services.
- **Production database:** PostgreSQL is the preferred database for production and serious multi-user deployments.
- **SQLite support:** SQLite remains a first-class supported option for local development, lightweight/single-node deployments, and fast isolated tests. It must not become a second-class code path.

## Database compatibility policy

The application must support both SQLite and PostgreSQL through SQLAlchemy.

1. Keep database-specific SQL out of feature/application services.
2. Use portable SQLAlchemy types, constraints, indexes, and queries by default.
3. Use Alembic migrations that work on both dialects where possible.
4. When a migration genuinely needs dialect-specific behavior, branch explicitly on the dialect and test both paths.
5. Keep SQLite tests in CI. Add PostgreSQL integration tests in CI for behavior SQLite cannot faithfully represent (for example, concurrency, constraint behavior, JSON, or PostgreSQL-specific features).
6. Document both connection-string forms and setup procedures:
   - SQLite: `sqlite:///./app.db`
   - PostgreSQL: `postgresql+psycopg://user:password@localhost:5432/pyx_be`
7. Do not silently use SQLite in production. Production configuration should explicitly select PostgreSQL unless an operator deliberately opts into another supported deployment mode.
8. Avoid relying on SQLite-only behavior (such as implicit schema creation) in application code. Alembic remains the schema lifecycle mechanism.

## Branch strategy

| Workstream | Branch | Base | Purpose |
|---|---|---|---|
| P0 — platform foundations | `feature/p0-multitenant-foundations` | `main` | Tenant model, authorization foundations, database portability, migrations and tests |
| P1 — inbound MCP | `feature/p1-inbound-mcp` | `main` | MCP server, OAuth resource validation, tool registry and first tools |

P1 is intentionally a separate workstream. Once P0 is reviewed and merged, update/rebase P1 onto the resulting `main` before implementing MCP features that depend on tenant and integration identities.

## Delivery status

P0 is in progress. The first vertical slice is committed: database configuration for SQLite/PostgreSQL, organization and membership bootstrap, verified tenant selection, tenant-scoped items, a data backfill migration, documentation and CI jobs. Normalized permission policies and integration identity are not implemented yet. The latest CI run is being used to validate lint, formatting, migration and tests on both database engines.

P0 implementation is underway. The first vertical slice (database configuration, organization bootstrap, membership-based tenant resolution, tenant-scoped items and an upgrade migration) is committed on the P0 branch. Remaining P0 work includes normalized role/permission policies, integration identity, PostgreSQL/SQLite CI validation, and broader migration/security coverage.

- [x] Create P0 implementation branch.
- [x] Create P1 implementation branch.
- [ ] Complete P0 and merge it to `main`.
- [ ] Rebase/update P1 on the merged P0 baseline.
- [ ] Complete P1 and merge it to `main`.

---

## P0 — Multi-tenant platform foundations

**Branch:** `feature/p0-multitenant-foundations`

**Goal:** make the existing REST backend safely serve multiple organizations while retaining SQLite and PostgreSQL support.

### P0.1 — Database portability and application lifecycle

- [x] Keep synchronous SQLAlchemy 2.x initially; do not combine tenancy work with an unnecessary async ORM migration.
- [x] Add and document the PostgreSQL driver (psycopg 3) and supported URL format.
- [x] Centralize engine/session construction so settings can be injected and tests can create isolated engines.
- [x] Preserve SQLite support, including correct SQLite connection options and in-memory test behavior.
- [x] Ensure Alembic uses the same configured database URL and imports all ORM models into metadata.
- [ ] Verify migrations against both SQLite and PostgreSQL.
- [x] Make production configuration explicitly validate the selected database and fail clearly for unsupported or accidental configurations.

**Acceptance criteria**
- The same application test suite passes against SQLite.
- A PostgreSQL integration test job can create the schema, run migrations, and exercise core CRUD/authentication flows.
- No feature service contains dialect-specific SQL.
- No application startup path calls `Base.metadata.create_all()` as a substitute for migrations.

### P0.2 — Organization and membership domain

- [x] Add `Organization` with stable ID, name, slug, active state and timestamps.
- [x] Add `Membership` linking users to organizations, with active/invited/suspended state and role assignment.
- [x] Support users belonging to multiple organizations.
- [x] Define the initial organization bootstrap flow for registration/first use.
- [x] Add organization and membership repositories, services, schemas and REST endpoints.
- [x] Prevent duplicate memberships and duplicate organization slugs with database constraints.
- [ ] Define deletion/deactivation behavior without accidentally deleting a user's other organization memberships or data.

**Acceptance criteria**
- A user can belong to two organizations.
- Membership state is checked on every tenant-scoped request.
- An inactive organization or suspended membership cannot be used as an active tenant context.

### P0.3 — Roles, permissions and tenant context

- [ ] Replace the global `User.role` authorization assumption with organization-scoped membership roles.
- [ ] Add role and permission models (or an equivalently explicit, normalized policy representation).
- [ ] Seed a small, documented default permission catalog and initial roles.
- [x] Introduce an immutable request/application `TenantContext` containing organization ID, authenticated user ID and resolved permissions.
- [x] Resolve the active organization from a trusted source (for example, a validated organization claim or explicit organization selection checked against membership); never trust an arbitrary organization ID from a body or MCP tool argument.
- [ ] Centralize authorization checks in application-level policies/services.
- [ ] Keep authentication (who is calling) separate from authorization (what they may do).

**Acceptance criteria**
- A user's role in Organization A does not grant permissions in Organization B.
- No tenant context is created for missing, inactive or unauthorized memberships.
- The legacy global admin check is removed or explicitly migrated to a platform-admin concept, not silently treated as a tenant role.

### P0.4 — Tenant-scope existing features

- [x] Add `organization_id` to tenant-owned resources, starting with `Item`.
- [x] Update repository contracts so tenant-owned reads, updates and deletes always include organization scope.
- [x] Ensure list endpoints cannot leak records across organizations.
- [x] Decide and document the migration/backfill strategy for existing users and items.
- [ ] Keep user ownership checks where relevant, but do not use user ownership as a substitute for tenant isolation.
- [ ] Add cross-tenant foreign-key and uniqueness constraints where practical and portable.

**Acceptance criteria**
- Two users in the same organization can access resources according to their permissions.
- Users in different organizations cannot access each other's tenant-owned records.
- Cross-tenant ID substitution returns the same non-disclosing not-found behavior as an unknown resource.

### P0.5 — Integration identity foundation

- [ ] Add an `Integration` entity representing a registered custom application/client, scoped to an organization.
- [ ] Add credential metadata and revocation state; store secret material outside ordinary application tables (secret manager or encrypted secret store).
- [ ] Add explicit integration permission grants.
- [ ] Distinguish app-only identity from user-delegated execution.
- [ ] Add integration registration, enable/disable and revocation service/API operations.
- [ ] Do not implement MCP transport or OAuth authorization-server behavior in P0; those belong to P1.

**Acceptance criteria**
- An organization can register and revoke an integration.
- An integration cannot be assigned permissions outside the organization that owns it.
- Secret values are never returned from API responses or written to logs.

### P0.6 — Test, migration and documentation baseline

- [ ] Add tests for multi-organization membership, tenant resolution, role/permission isolation and cross-tenant item access.
- [ ] Add tests for integration ownership, permission grants and credential revocation.
- [x] Keep the existing SQLite test fixture and make it independent of the application's global engine.
- [ ] Add PostgreSQL integration coverage for migrations and tenant constraints.
- [x] Add upgrade/backfill migration(s) for existing schema/data; do not tell users to stamp an old database or discard it as the normal upgrade path.
- [x] Update README, ARCHITECTURE and environment examples with SQLite and PostgreSQL setup.
- [ ] Ensure CI runs formatting, lint, tests and migration checks.

**P0 exit criteria**
- All P0 acceptance criteria are met.
- Existing installations have a documented, tested upgrade path.
- SQLite and PostgreSQL both pass the supported test matrix.
- Tenant-isolation tests are mandatory CI checks.
- No MCP endpoint is exposed yet; the platform is ready for P1 to add it safely.

---

## P1 — Inbound MCP platform

**Branch:** `feature/p1-inbound-mcp`

**Goal:** expose selected platform capabilities to external MCP clients, reusing P0 application services and identity/tenant boundaries.

### P1.1 — MCP server and transport

- [ ] Add the official MCP Python SDK and pin a compatible version range.
- [ ] Implement Streamable HTTP transport.
- [ ] Keep MCP transport/lifecycle separate from REST routing, even if initially hosted in the same process.
- [ ] Add health/readiness and graceful lifecycle handling.

### P1.2 — Authentication and execution context

- [ ] Implement OAuth 2.1-compatible protected-resource token validation.
- [ ] Validate signature, issuer, audience/resource, expiry and scopes.
- [ ] Resolve integration identity, organization and optional delegated user from trusted validated claims.
- [ ] Reject caller-supplied tenant identifiers that conflict with authenticated context.
- [ ] Add rate limits, revocation handling and security-focused origin/host configuration.

### P1.3 — Tool registry and contracts

- [ ] Implement explicit typed tool definitions with input/output schemas.
- [ ] Declare required permissions, user-context requirements and destructive-operation metadata.
- [ ] Filter discovery by authorization, while independently authorizing every invocation.
- [ ] Version externally visible tool contracts and add schema contract tests.
- [ ] Do not support arbitrary tenant-provided Python imports or code execution.

### P1.4 — First MCP tools

- [ ] Add read-only context/health and current-organization tools.
- [ ] Add read-only users/items tools using the same application services as REST.
- [ ] Add controlled write tools only after auditing, approval and permission checks are in place.
- [ ] Return structured, bounded, non-sensitive results.

### P1.5 — Audit and operations

- [ ] Record organization, integration, optional user, tool name, outcome and duration for every invocation.
- [ ] Redact secrets and sensitive arguments.
- [ ] Add per-integration and per-tenant quotas/rate limits.
- [ ] Add metrics and structured logs without leaking credentials.

**P1 exit criteria**
- An external MCP client can authenticate and discover only authorized tools.
- Unauthorized direct tool invocation is rejected even if the tool was hidden during discovery.
- Tool execution calls P0 application services and respects tenant boundaries.
- All tool executions are auditable and credentials can be revoked.

---

## P2 — Production platform capabilities

- [ ] Background worker abstraction and reliable retries.
- [ ] Transactional outbox for events emitted from database transactions.
- [ ] Tenant-scoped file metadata and private object storage.
- [ ] Audit/activity APIs and retention policies.
- [ ] Webhooks and event subscriptions.
- [ ] Operational metrics, tracing, backup/restore and disaster-recovery guidance.

## P3 — Hybrid hosting and extensibility

- [ ] Shared MCP deployment remains the default.
- [ ] Add dedicated MCP process/container deployment for selected tenants.
- [ ] Add tenant allowlists, resource limits, deployment health and lifecycle management.
- [ ] Document that a dedicated process alone is not a full data-isolation boundary; add database/network isolation where required.
- [ ] Add custom application catalog, versioned manifests and tenant enablement.
- [ ] Add feature flags, tenant settings, usage metering and billing only when required by product needs.

## Cross-cutting engineering rules

- Business/application services must not depend on FastAPI or MCP protocol types.
- REST and MCP are adapters; neither contains duplicated business rules.
- Repositories never commit transactions.
- Application use cases own transaction boundaries.
- Tenant-owned repository operations require an explicit tenant context or organization ID.
- Secrets are stored and logged safely.
- Public API and MCP contracts are tested for backward compatibility.
- Prefer portable SQLAlchemy/Alembic behavior; test SQLite and PostgreSQL rather than assuming dialect equivalence.
- Keep the codebase a modular monolith until independent scaling, ownership or isolation requirements justify a service boundary.

## Working agreement

- Implement one coherent milestone at a time.
- Keep P0 and P1 work on their respective branches.
- Update the checkboxes in this file as work lands.
- Each milestone should include tests and migration notes, not just implementation code.
- Do not merge a branch until its acceptance criteria and CI checks are satisfied.
