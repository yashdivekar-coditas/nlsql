from abc import ABC, abstractmethod
from typing import Any, Literal
from uuid import UUID

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from src.core.config import settings
from src.core.logger import LOGGER
from src.core.security import decrypt_password


class BaseQueryExecutor(ABC):
    @abstractmethod
    async def execute(self, connection: Any, sql: str, query_id: UUID) -> dict:
        """Execute a SQL query on a target database using connection details."""


from collections import OrderedDict


class DirectQueryExecutor(BaseQueryExecutor):
    _engines: OrderedDict[UUID, AsyncEngine] = OrderedDict()
    MAX_ENGINES = 100

    @classmethod
    async def get_engine(cls, connection: Any) -> AsyncEngine:
        cache_key = connection.id
        if cache_key in cls._engines:
            # Move to end (LRU behavior)
            cls._engines.move_to_end(cache_key)
            return cls._engines[cache_key]

        if len(cls._engines) >= cls.MAX_ENGINES:
            # Evict the oldest engine
            old_key, old_engine = cls._engines.popitem(last=False)
            LOGGER.info(
                "Evicting engine for connection %s from cache to prevent overload",
                old_key,
            )
            await old_engine.dispose()

        cfg = connection.direct_config
        password = (
            decrypt_password(cfg.encrypted_password) if cfg.encrypted_password else ""
        )
        db_url = f"postgresql+asyncpg://{cfg.username}:{password}@{cfg.host}:{cfg.port}/{cfg.db_name}"
        timeout_ms = settings.STATEMENT_TIMEOUT_MS
        LOGGER.info(
            "Creating cached AsyncEngine for direct connection %s (%s:%d)",
            connection.id,
            cfg.host,
            cfg.port,
        )

        engine = create_async_engine(
            db_url, connect_args={"timeout": timeout_ms / 1000.0}
        )
        cls._engines[cache_key] = engine
        return engine

    @classmethod
    def clear_engine(cls, connection_id: UUID) -> None:
        """Invalidate the cached engine for a specific connection (e.g., on credential rotation)."""
        engine = cls._engines.pop(connection_id, None)
        if engine:
            LOGGER.info(
                "Clearing cached engine for connection %s due to update/deletion",
                connection_id,
            )
            import asyncio

            asyncio.create_task(engine.dispose())

    @classmethod
    async def dispose_all(cls) -> None:
        """Dispose of all cached engines."""
        LOGGER.info("Disposing all cached async engines")
        while cls._engines:
            _, engine = cls._engines.popitem(last=False)
            await engine.dispose()

    async def execute(self, connection: Any, sql: str, query_id: UUID) -> dict:
        if not connection.direct_config:
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "truncated": False,
                "error": "Direct connection direct_config is missing.",
            }

        engine = await self.get_engine(connection)
        timeout_ms = settings.STATEMENT_TIMEOUT_MS
        row_cap = settings.ROW_CAP_LIMIT

        try:
            async with engine.connect() as conn:
                await conn.execute(text(f"SET statement_timeout = {timeout_ms};"))
                result = await conn.execute(text(sql))

                rows = result.fetchmany(row_cap + 1)
                columns = list(result.keys())

                truncated = len(rows) > row_cap
                if truncated:
                    rows = rows[:row_cap]

                # Convert raw database rows containing non-JSON objects (like UUIDs, datetimes)
                # to safe JSON-serializable standard Python types.
                import json

                raw_dict_rows = [dict(row._mapping) for row in rows]
                serializable_rows = json.loads(json.dumps(raw_dict_rows, default=str))

                return {
                    "columns": columns,
                    "rows": serializable_rows,
                    "row_count": len(serializable_rows),
                    "truncated": truncated,
                    "error": None,
                }
        except Exception as e:
            LOGGER.error("Direct query execution error: %s", str(e))
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "truncated": False,
                "error": str(e),
            }


class IndirectQueryExecutor(BaseQueryExecutor):
    _client: httpx.AsyncClient | None = None

    @classmethod
    def get_client(cls) -> httpx.AsyncClient:
        if cls._client is None:
            cls._client = httpx.AsyncClient()
        return cls._client

    @classmethod
    async def dispose_client(cls) -> None:
        if cls._client is not None:
            LOGGER.info("Closing shared httpx AsyncClient for indirect queries")
            await cls._client.aclose()
            cls._client = None

    async def execute(self, connection: Any, sql: str, query_id: UUID) -> dict:
        cfg = connection.indirect_config
        if not cfg:
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "truncated": False,
                "error": "Indirect connection indirect_config is missing.",
            }

        callback_url = cfg.callback_url
        auth_token = (
            decrypt_password(cfg.encrypted_auth_token)
            if cfg.encrypted_auth_token
            else None
        )

        headers = {}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        LOGGER.info("Executing indirect query via callback: %s", callback_url)
        try:
            client = self.get_client()
            response = await client.post(
                callback_url,
                json={"sql": sql, "query_id": str(query_id)},
                headers=headers,
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()
            return {
                "columns": data.get("columns", []),
                "rows": data.get("rows", []),
                "row_count": len(data.get("rows", [])),
                "truncated": data.get("truncated", False),
                "error": data.get("error", None),
            }
        except Exception as e:
            LOGGER.error("Indirect callback execution error: %s", str(e))
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "truncated": False,
                "error": f"Client callback failed: {e!s}",
            }


class QueryExecutorFactory:
    _executors = {"direct": DirectQueryExecutor(), "indirect": IndirectQueryExecutor()}

    @classmethod
    def get_executor(
        cls, connection_type: Literal["direct", "indirect"]
    ) -> BaseQueryExecutor:
        executor = cls._executors.get(connection_type)
        if not executor:
            raise ValueError(f"Unknown executor type: {connection_type}")
        return executor
