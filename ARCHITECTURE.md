# Architecture

## Feature-oriented structure

All business capabilities live under `app/features/<feature>`.

A feature owns its:
- HTTP router
- Pydantic schemas
- business/application service
- SQLAlchemy model where appropriate
- repository boundary

Cross-cutting concerns belong in `app/core`, while infrastructure adapters belong in `app/infrastructure`.

## Dependency rule

```text
router
  -> service
      -> repository
          -> SQLAlchemy
```

Routers translate HTTP concerns. Services implement business operations. Repositories perform persistence operations.

## Transactions

Repositories never call `commit()`.

The application service owns the transaction for a use case:

```text
service
  -> repository.create()
  -> repository.create()
  -> db.commit()
```

This allows multiple writes to share one atomic transaction.

For larger systems, the same boundary can evolve into an explicit Unit of Work without changing routers.

## Authorization

Authentication is represented by `get_current_active_user`.

Authorization is represented by ownership checks or explicit policy dependencies. The item feature demonstrates ownership isolation by always querying with both `item_id` and `owner_id`.

## Adding a feature

Create:

```text
app/features/orders/
├── __init__.py
├── models.py
├── repository.py
├── router.py
├── schemas.py
└── service.py
```

Then register its router in `app/api/router.py`.

Avoid importing another feature's SQLAlchemy internals directly. Prefer a service/repository API when cross-feature collaboration is required.

## Evolution path

For larger applications:
1. Add explicit command/query objects.
2. Introduce a Unit of Work.
3. Split repositories into read/write interfaces if necessary.
4. Add domain events for cross-feature side effects.
5. Add background jobs for asynchronous work.
6. Move integration adapters under `app/infrastructure`.
