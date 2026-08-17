"""
Async engine, session factory, and the ContextVar that lets repositories
reach the active session without it being threaded through every
service method call.

Why a ContextVar instead of passing `session` everywhere: the
Service -> Repository call chain in this codebase is often several
calls deep (Service composes other Services), and passing `session` as
an explicit argument through all of them adds noise without adding
safety — FastAPI's request scope already guarantees one session per
request via `get_db_session`.
"""

from contextvars import ContextVar

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    future=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Set by get_db_session() at the start of every request; read by
# BaseRepository._get_session(). Never set this manually outside a
# dependency / test fixture.
db_session_var: ContextVar[AsyncSession] = ContextVar("db_session")
