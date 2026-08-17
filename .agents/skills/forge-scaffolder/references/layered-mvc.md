# `layered-mvc` template — architecture reference

Read this when working inside a project whose `.forge/project.yaml` says
`template: layered-mvc`, or when deciding whether it fits a new request.

## Shape

```
Router  -->  Service  -->  Repository  -->  AsyncSession (SQLAlchemy)
```

- **Router** (`src/modules/<name>/routers/<name>.py`): Pydantic validation
  + RBAC only. Never imports SQLAlchemy directly.
- **Service** (`services/<name>.py`): business logic, orchestrates one or
  more repositories.
- **Repository** (`repositories/<name>.py`): subclasses the shared
  `BaseRepository` (`src/shared/repositories/base.py`) for CRUD + dynamic
  filters — don't write raw `select()` queries in a service when a
  `BaseRepository` method already covers it.
- **Models**: SQLAlchemy models inherit `(Base, AuditMixin)` —
  `AuditMixin` gives `id`, `created_at`, `updated_at`, `deleted_at`
  (soft delete) for free. Never add your own `id`/timestamp columns.

## Session & transactions

The DB session lives in a `ContextVar`, activated per-request by
`Depends(get_db_session)` (`src/core/dependencies.py`). Repositories pull
it from there — **never pass a session as a function argument** in this
codebase; that's an intentional deviation from "textbook" FastAPI
tutorials, not an oversight.

## Filters

`BaseRepository` reads filter schema fields named `<column>_<operator>`
(e.g. `email_ilike`, `age_ge`, `status_in`) and applies the matching SQL
operator automatically — see `src/shared/repositories/base.py`'s
`filter_registry`. Add new filter fields to a module's
`<Name>FilterSchema`, don't hand-write the query.

## Exceptions

Raise `NotFoundError` / `ConflictError` / `ForbiddenError` /
`UnauthorizedError` / `BadRequestError` from `src/core/exceptions.py` (or
a module-specific subclass, see `src/modules/<name>/exceptions.py`).
There's one global handler in `main.py` — routers never need their own
`try/except`.

## Auth

`src/modules/auth` ships JWT issuance and `Depends(RBAC(allowed_roles=[...]))`
role gating, but does **not** assume a user table exists. It expects to be
wired to whichever module owns user records — check
`src/modules/auth/services/auth_service.py`'s docstring for the exact
wiring once a user-identity module exists.

## Adding a module

`forge module <Name>` — do not hand-create files under `src/modules/`.
It also runs `alembic revision --autogenerate` for the new table, so
make sure prior migrations are already applied (`uv run alembic upgrade
head`) before adding another module, or the autogenerate step will
correctly refuse and you'll need to run it manually afterward.
