# nlsql

Scaffolded with `forge` (template: layered-mvc).

## Setup

```bash
cp .env.example .env     # edit values — especially SECRET_KEY
uv sync
uv run alembic upgrade head
uv run uvicorn src.main:app --reload
```

## Add a domain module

```bash
forge module <Name> --template layered-mvc --project-dir .
# e.g.
forge module RepairRequest --template layered-mvc --project-dir .
```

This generates `src/modules/<name>/{models,schemas,repositories,services,routers}`,
registers the model in `src/core/db/model_registry.py`, wires the router into
`src/api/v1/router.py`, and generates an Alembic migration.

## Architecture

```
Router  -->  Service  -->  Repository  -->  AsyncSession (SQLAlchemy)
```

- **Router**: validates payloads via Pydantic, enforces RBAC, calls a Service. Never touches SQLAlchemy directly.
- **Service**: business rules, orchestration across repositories/other services.
- **Repository**: subclasses `BaseRepository`; owns querying/writes for one model.
- **shared/**: `AuditMixin` (id/created_at/updated_at/deleted_at), `BaseSchema`, generic `BaseRepository`.

## Auth

`src/modules/auth` ships JWT issuance (`JwtService`), password hashing
(`AuthService.hash_password` / `verify_password`), and role gating
(`Depends(RBAC(allowed_roles=[...]))`). It does **not** assume a user
table exists yet — wire `AuthService(user_lookup=UserRepository())`
once you've generated your identity module. See
`src/modules/auth/services/auth_service.py` for the exact wiring.

## Migrations

```bash
uv run alembic revision --autogenerate -m "message"
uv run alembic upgrade head
```
