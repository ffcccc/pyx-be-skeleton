# Implementation Roadmap

This roadmap tracks the evolution of **pyx-be-skeleton** into a reusable, multi-tenant backend platform with an inbound MCP interface and hybrid hosting.

## Product and architecture decisions

- **Application model:** multi-tenant. A user can belong to more than one organization; organization membership is the tenant boundary.
- **MCP role:** inbound. The platform exposes selected application capabilities to external MCP clients.
- **Hosting:** hybrid. Shared hosting is the default; selected integrations/tenants may run in dedicated MCP deployments without forking business logic.
- **Architecture:** modular monolith first. REST and MCP are adapters over the same application services.
- **Production database:** PostgreSQL is preferred for production and serious multi-user deployments.
- **SQLite support:** SQLite remains first-class for local development, lightweight/single-node deployments and isolated tests.

## Database compatibility policy

The application supports SQLite and PostgreSQL through SQLAlchemy. Prefer portable types, constraints, indexes and queries; keep database-specific SQL out of application services; test migrations and supported behavior on both dialects. Do not silently use SQLite in production.

## Branch strategy

| Workstream | Branch | Base | Purpose |
|---|---|---|---|
| P0 — platform foundations | `feature/p0-multitenant-foundations` | `main` | Tenant model, authorization foundations, database portability, migrations and tests |
| P1 — inbound MCP | `feature/p1-inbound-mcp` | `main` | MCP server, OAuth resource validation, tool registry and first tools |

P1 remains separate until P0 is reviewed and merged, then must be updated onto the merged P0 baseline.

## Delivery status

P0 is in progress. P0.1/P0.2 and the first tenant-scoped item slice are implemented. P0.3 adds normalized organization roles and permissions, immutable permission-bearing tenant context, centralized service policies and explicit preservation of legacy platform-admin status. P0 is not complete.

- [x] Create P0 implementation branch.
- [x] Create P1 implementation branch.
- [ ] Complete P0 and merge it to `main`.
- [ ] Rebase/update P1 on the merged P0 baseline.
- [ ] Complete P1 and merge it to `main`.

---

## P0 — Multi-tenant platform foundations

### P0.1 — Database portability and lifecycle
- [x] SQLAlchemy 2.x synchronous baseline.
- [x] PostgreSQL psycopg 3 and SQLite support.
- [x] Centralized engine/session construction and isolated test engines.
- [x] Alembic metadata registration and dual-database CI.

### P0.2 — Organization and membership
- [x] Organization and Membership models and endpoints.
- [x] Multiple organizations per user and registration bootstrap.
- [x] Membership verification and active organization selection.
- [ ] Define organization deletion/deactivation and retention semantics.

### P0.3 — Roles, permissions and tenant context
- [x] Replace tenant authorization's global User.role assumption with membership-scoped role assignments.
- [x] Add normalized Role, Permission and RolePermission association models.
- [x] Seed owner/admin/member roles and the documented permission catalog.
- [x] Resolve immutable TenantContext with organization, user, role and effective permissions.
- [x] Verify membership and organization state before constructing tenant context.
- [x] Centralize authorization in application policy code and enforce it in item services.
- [x] Preserve legacy global admins as explicit platform-admin markers, not tenant roles.
- [ ] Broaden role-isolation and tenant-isolation integration tests.

### P0.4 — Tenant-scope features
- [x] Add organization_id to Item and scope item repository operations.
- [x] Backfill existing users and items through an Alembic migration.
- [ ] Add cross-tenant foreign-key and uniqueness constraints where practical.

### P0.5 — Integration identity foundation
- [ ] Organization-scoped Integration entity.
- [ ] Credential metadata and revocation state with secure secret storage.
- [ ] Integration permission grants and app-only/delegated identity distinction.
- [ ] Registration, enable/disable and revocation operations.
- [ ] Keep MCP transport/OAuth authorization-server work in P1.

### P0.6 — Test, migration and documentation baseline
- [ ] Test multiple memberships, tenant resolution, role isolation and cross-tenant access.
- [ ] Test integration ownership, permission grants and credential revocation.
- [x] SQLite isolated test fixture and PostgreSQL migration/integration CI baseline.
- [x] Upgrade/backfill migrations and setup documentation.
- [x] CI formatting, lint, tests and migration checks.

**P0 exit criteria:** all P0 acceptance criteria, tested existing-installation upgrade, SQLite/PostgreSQL matrix, mandatory tenant-isolation tests, and no MCP endpoint before P1.

---

## P1 — Inbound MCP platform

- [ ] Add and pin the official MCP Python SDK.
- [ ] Implement Streamable HTTP transport and lifecycle/health handling.
- [ ] Validate OAuth 2.1-compatible bearer tokens (signature, issuer, audience/resource, expiry and scopes).
- [ ] Resolve integration, organization and optional delegated user from trusted claims.
- [ ] Add typed/versioned tool registry with discovery filtering and per-invocation authorization.
- [ ] Add read-only organization/items tools through shared application services.
- [ ] Add controlled writes only after audit and approval controls.
- [ ] Audit organization, integration, optional user, tool, outcome and duration; redact secrets.
- [ ] Add rate limits, quotas, metrics and structured logs.

## P2 — Production platform capabilities

- [ ] Background worker abstraction, retries and transactional outbox.
- [ ] Tenant-scoped file metadata and private object storage.
- [ ] Audit/activity APIs and retention policies.
- [ ] Webhooks, event subscriptions, metrics, tracing, backup/restore and disaster recovery.

## P3 — Hybrid hosting and extensibility

- [ ] Shared MCP deployment as default; dedicated tenant process/container when needed.
- [ ] Tenant allowlists, resource limits, health and lifecycle management.
- [ ] Stronger database/network isolation where required.
- [ ] Custom application catalog, versioned manifests and tenant enablement.
- [ ] Feature flags, tenant settings, usage metering and billing when justified.

## Cross-cutting rules

- Business services do not depend on FastAPI or MCP protocol types.
- REST and MCP are adapters over shared application services.
- Repositories never commit; use cases own transaction boundaries.
- Tenant-owned operations require explicit TenantContext.
- Secrets are stored/logged safely; API/MCP contracts are compatibility-tested.
- Keep a modular monolith until scaling, ownership or isolation requirements justify service boundaries.

## Working agreement

Implement one coherent milestone at a time; keep P0/P1 separate; update checkboxes; include tests and migration notes; do not merge before acceptance criteria and CI pass.
