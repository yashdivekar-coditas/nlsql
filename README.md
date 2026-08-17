# NLSQL — Natural Language to SQL Copilot

> Ask questions in plain English. Get SQL and results instantly.

NLSQL is a full-stack monorepo application that lets users connect to any database and query it using natural language. Under the hood it uses a **LangGraph-powered agent** to plan, validate, and execute SQL queries safely — then streams results back to a clean Next.js chat interface.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Monorepo                              │
│                                                              │
│   ┌──────────────────┐         ┌───────────────────────┐   │
│   │  nlsql-frontend  │ ──────► │       nlsql (API)     │   │
│   │   (Next.js 15)   │  REST   │    (FastAPI + Python) │   │
│   └──────────────────┘         └───────────┬───────────┘   │
│                                             │               │
│                             ┌───────────────▼─────────┐    │
│                             │   LangGraph SQL Agent   │    │
│                             │  plan → validate → exec  │    │
│                             └───────────────┬─────────┘    │
│                                             │               │
│                              ┌──────────────▼──────────┐   │
│                              │  User's Database (any)  │   │
│                              │  Postgres / MySQL / etc  │   │
│                              └─────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Repository Structure

```
nlsql/                    # Backend — FastAPI Python service
├── src/
│   ├── core/             # DB session, config, security, middleware
│   ├── shared/           # Base repository, audit mixin, base schemas
│   ├── api/              # API v1 router wiring
│   └── modules/
│       ├── auth/         # JWT auth, user management, RBAC
│       ├── connection/   # Multi-engine DB connection manager
│       ├── schema_metadata/ # Schema introspection, profiling & enrichment
│       ├── query_job/    # LangGraph agent, SQL generation, job tracking
│       └── session/      # Chat session management
├── alembic/              # Database migrations
└── pyproject.toml        # Python project config (uv)

nlsql-frontend/           # Frontend — Next.js 15 App Router
├── src/
│   ├── app/              # Pages: auth, connections, chat, schema
│   ├── components/       # Shared UI components (shadcn/ui)
│   ├── features/         # Feature-specific hooks (query, schema, sessions)
│   ├── providers/        # Auth, Theme, React Query providers
│   ├── hooks/            # Generic utility hooks
│   └── lib/              # API client, types, validators
└── package.json
```

---

## Features

- 🔐 **JWT Authentication** — Secure login, role-based access control
- 🔗 **Multi-Engine Connections** — Connect to Postgres, MySQL, and more
- 🧠 **LangGraph SQL Agent** — Plan → validate → execute with safety checks
- 📊 **Schema Browser** — Visual explorer of tables, columns, and relationships
- 💬 **Chat Interface** — Conversational query experience with SQL annotations
- 🌗 **Dark / Light Mode** — Full theme support via shadcn/ui + Tailwind

---

## Getting Started

### Prerequisites
- Python 3.12+ with [`uv`](https://github.com/astral-sh/uv)
- Node.js 20+

### Backend Setup

```bash
cd nlsql

# Copy and configure environment variables
cp .env.example .env   # Edit SECRET_KEY, DATABASE_URL, OPENAI_API_KEY etc.

# Install dependencies
uv sync

# Run database migrations
uv run alembic upgrade head

# Seed sample data (optional)
uv run python seed.py

# Start the API server
uv run uvicorn src.main:app --reload
# API available at http://localhost:8000
```

### Frontend Setup

```bash
cd nlsql-frontend

# Install dependencies
npm install

# Start the development server
npm run dev
# App available at http://localhost:3000
```

---

## Development Workflow

This monorepo follows a **feature branch → dev → main** Git flow:

| Branch | Purpose |
|---|---|
| `main` | Production-ready releases |
| `dev` | Integration branch for completed features |
| `feat/*` | Individual feature development |

### Creating a new feature

```bash
# Branch off dev
git checkout dev
git checkout -b feat/your-feature-name

# Work, commit...
git commit -m "feat(scope): description of your change"

# Merge back to dev via pull request
```

### Commit Convention

Follows [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(scope): add new feature
fix(scope): fix a bug
chore: maintenance tasks
docs: documentation updates
refactor: code changes without new features
```

---

## Backend Architecture

```
Router → Service → Repository → AsyncSession (SQLAlchemy)
```

- **Router** — Pydantic validation, RBAC enforcement, delegates to Service
- **Service** — Business logic, orchestration across repositories
- **Repository** — SQLAlchemy queries and writes scoped to one model
- **Agent** — LangGraph state machine for SQL planning and execution

---

## Environment Variables

### Backend (`nlsql/.env`)

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection URL |
| `SECRET_KEY` | JWT signing secret (keep this safe!) |
| `OPENAI_API_KEY` | OpenAI API key for the LLM agent |
| `ALGORITHM` | JWT algorithm (default: HS256) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token expiry |

---

## License

MIT
