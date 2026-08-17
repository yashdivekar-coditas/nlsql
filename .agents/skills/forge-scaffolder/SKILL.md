---
name: forge-scaffolder
description: Scaffolds new FastAPI projects and adds domain modules or microservices using the `forge` CLI, which encodes our team's production coding standards (a layered Router/Service/Repository architecture, or an independently-deployable microservices architecture). Use whenever the user asks to create a new FastAPI project/service/API in Python, set up a new backend, add a domain module or CRUD resource, add a microservice, or scaffold boilerplate that should follow the team's established structure rather than a generic FastAPI template.
---

# forge — FastAPI project & module scaffolder

`forge` is a locally-installed CLI (not a library) that generates whole,
working FastAPI codebases matching this team's two standards, and adds
new domain modules/services to a project already created with it. It
exists specifically so nobody — human or agent — hand-writes this
boilerplate from scratch or reinvents its structure.

**Golden rule: never hand-write the folder structure, session/config
plumbing, or router-registration boilerplate this tool produces.** If
the task is "create a new FastAPI project" or "add a module/service to
an existing forge-scaffolded project," run `forge`, don't write the
files yourself.

## 0. Check forge is available

```bash
command -v forge
```

If missing, it needs installing once per machine — do NOT try to
`pip install` it as a library. From the tool's repo:

```bash
./install.sh          # or: uv tool install .
```

This installs a standalone `forge` command via `uv tool install` (same
mechanism as `ruff`). If `uv` itself is missing, `install.sh` bootstraps
it. If the tool's repo location isn't known, ask the user rather than
guessing a path.

## 1. Decide: new project, or add to an existing one?

- A directory containing `.forge/project.yaml` was created by `forge` —
  read that file to see which `template` it uses, then skip straight to
  step 3 (adding a module/service). Don't ask the user which template;
  it's already recorded.
- No such marker, or the user explicitly wants a fresh repo → step 2.

## 2. Scaffold a new project — always non-interactively

`forge new` has an interactive wizard, but **you are running
non-interactively (no TTY), so never invoke bare `forge` or `forge new`
with no arguments** — it will (correctly) refuse rather than hang. Always
pass flags, or use a config file:

```bash
forge new <project_name> --template <key> --db postgresql|sqlite [--no-git]
```

or, to also seed starting modules in one shot:

```bash
forge config init --out forge.config.yaml   # writes a starter file
# edit forge.config.yaml (name/template/db/git/modules), then:
forge new --config forge.config.yaml
```

Run `forge templates` first if you're unsure which template keys exist
right now — **the list can grow over time (new templates get added
without this skill being updated), so don't assume only the templates
named below exist.** As of this writing there are two:

| key | when to pick it |
|---|---|
| `layered-mvc` | A single FastAPI service/API with a real database — most "build me an API for X" requests. See `references/layered-mvc.md`. |
| `microservice` | Multiple independent domains that should deploy/scale separately (e.g. "student service," "faculty service"), with a local-dev gateway mounting them. See `references/microservice.md`. |

If genuinely unsure which the user wants, ask — don't default silently
for an ambiguous "build me a backend" request when it could reasonably
be either.

## 3. Add a domain module / service to an existing project

```bash
cd <project_dir>
forge module <Name>          # e.g. forge module RepairRequest, forge module Faculty
```

Template is auto-detected from `.forge/project.yaml`; only pass
`--template` to override it. This single command generates the
model/schema/repository/service/router (or
models/repository/service/controller for microservice) files **and**
wires the new module into the project — registers it with the DB model
registry, the versioned API router, the gateway mount table, and
`docker-compose.yml`, as applicable to the template. Check the command's
own output for exactly what it touched.

## 4. After scaffolding

Read the generated project's `README.md` — it has the exact commands for
that specific template (dependency sync, migrations, run command). Don't
guess `uvicorn` entrypoints or ports; they differ by template and, for
microservices, by which port `forge` auto-assigned that service.

## 5. Editing already-scaffolded files

Files like `src/core/db/model_registry.py`, `src/api/v1/router.py`,
`gateway/main.py`, and `docker-compose.yml` contain marker comments
(`# forge:...`) that `forge module` inserts new lines next to. If you
must hand-edit one of these, preserve the marker comments exactly —
removing them breaks future `forge module` runs for that project.

## Extending forge itself

If the user wants a new architecture style (e.g. "add a modular-MVC
template" or "add a GraphQL template"), that's a change to the `forge`
tool's own `templates/` directory (a new `manifest.yaml` + `project/` +
`module/` tree — no code changes needed), not something to build inside
a generated project. See the tool repo's own `README.md`.
