"""
Global FastAPI dependencies shared across every module.

get_db_session is the only place a database transaction boundary is
opened: commit happens automatically when the request handler returns
without raising, rollback happens automatically on any exception.
Routers depend on it indirectly (via each module's `_service` provider
function) purely to activate the session ContextVar — the session
object itself is never touched inside a router.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.db.session import async_session_factory, db_session_var


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        token = db_session_var.set(session)
        try:
            async with session.begin():
                yield session
        finally:
            db_session_var.reset(token)
