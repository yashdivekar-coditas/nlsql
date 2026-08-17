# `microservice` template — architecture reference

Read this when working inside a project whose `.forge/project.yaml` says
`template: microservice`, or when deciding whether it fits a new request
(multiple independently-deployable domains, e.g. "student service" +
"faculty service" + "library service").

## Shape

Each service in `services/<name>/` is a **fully standalone FastAPI app**,
not a module mounted inside one shared process:

```
Controller  -->  Service  -->  Repository  -->  in-memory store (by default)
```

- **Controller** (`controller/<name>.py`): `APIRouter`, request/response
  only.
- **Service** (`service/<name>.py`): business logic. Calls to *other*
  services belong here, via `shared.http_client.ServiceClient` — never
  reach into another service's repository/storage directly
  (database-per-service).
- **Repository** (`repository/<name>.py`): in-memory dict store by
  default so a fresh service works with zero setup. If a service needs
  real persistence, swap the repository's internals for a real DB client
  — the `layered-mvc` template's `BaseRepository` + `AuditMixin` is a
  ready-made async-SQLAlchemy pattern to borrow from if useful.
- **models/**: plain Pydantic models (no ORM by default).

## Each service is genuinely standalone

`services/<name>/main.py` creates its own `FastAPI` app and is runnable
on its own port:

```bash
uv run uvicorn services.<name>.main:app --port <its port> --reload
```

The **gateway** (`gateway/main.py`) mounts every service's app in-process
under a path prefix purely for local-dev convenience (`gateway.mount("/<name>",
<name>_app)`) — it is not a network dependency between services. Don't
assume services must go through the gateway to reach each other; they
call one another directly via `shared.http_client.ServiceClient`, or
through the gateway if that's what the deployment topology calls for.

## Ports

`forge module <Name>` auto-assigns the next free port (tracked in
`.forge/project.yaml`) and bakes it into that service's `main.py` and
`Dockerfile`. Don't hardcode or guess a port when adding a service —
let `forge` assign it, then read it back out of the generated
`main.py`/`Dockerfile` if you need it.

## Logging

Every service (and the gateway) calls
`shared.logging.configure_logging(service_name)` once at startup and
installs `request_logging_middleware` — logs go to stdout and a rotating
file per service under `logs/`. Use the returned bound logger rather
than `print()` or a fresh `logging.getLogger()`.

## Deployment

`docker-compose.yml` builds **each service as its own independent image**
from its own `Dockerfile` (plus a separate gateway image). `forge module`
adds new services to this file automatically. Services can be
deployed/scaled/restarted independently of one another and of the
gateway.

## Adding a service

`forge module <Name>` — do not hand-create files under `services/`. It
wires the new service into both `gateway/main.py`'s mount table and
`docker-compose.yml` automatically.
