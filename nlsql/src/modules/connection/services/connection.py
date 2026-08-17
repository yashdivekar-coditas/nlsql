from uuid import UUID

from src.core.exceptions import NotFoundError
from src.core.logger import LOGGER

from ..models import Connection
from ..repositories.connection import ConnectionRepository
from ..schemas.connection import (
    ConnectionCreate,
    ConnectionFilterSchema,
    ConnectionResponse,
    ConnectionUpdate,
)
from .execution_factory import QueryExecutorFactory


class ConnectionService:
    def __init__(self) -> None:
        self.repo = ConnectionRepository()

    async def list_connections(
        self, user_id: UUID, filters: ConnectionFilterSchema | None = None
    ) -> list[ConnectionResponse]:
        LOGGER.debug("Listing connections with filters: %s", filters)
        if filters is None:
            filters = ConnectionFilterSchema()
        filters.user_id_eq = user_id
        return await self.repo.get_all_records(
            filters=filters,
            load_relations=[
                Connection.direct_config,
                Connection.indirect_config,
                Connection.llm_configs,
            ],
        )

    async def get_connection(
        self, connection_id: UUID, user_id: UUID
    ) -> ConnectionResponse:
        db_conn = await self.repo.get_raw_with_configs(connection_id)
        if db_conn.user_id != user_id:
            raise NotFoundError("Connection", connection_id)
        return ConnectionResponse.model_validate(db_conn)

    async def create_connection(
        self, data: ConnectionCreate, user_id: UUID
    ) -> ConnectionResponse:
        LOGGER.info("Creating connection: %s for user %s", data.name, user_id)
        return await self.repo.create_record_for_user(data, user_id)

    async def update_connection(
        self, connection_id: UUID, data: ConnectionUpdate, user_id: UUID
    ) -> ConnectionResponse:
        # Verify ownership first
        await self.get_connection(connection_id, user_id)
        res = await self.repo.update_record(connection_id, data)
        # Clear engine cache to pick up any updated credentials or host/port details
        QueryExecutorFactory.get_executor("direct").clear_engine(connection_id)
        return res

    async def delete_connection(self, connection_id: UUID, user_id: UUID) -> UUID:
        # Verify ownership first
        await self.get_connection(connection_id, user_id)
        # Invalidate engine cache
        QueryExecutorFactory.get_executor("direct").clear_engine(connection_id)
        return await self.repo.remove_record(connection_id, hard=True)

    async def execute_query(
        self, connection_id: UUID, sql: str, query_id: UUID
    ) -> dict:
        """Execute a SQL query using the connection type (direct or indirect) via Factory Pattern."""
        db_conn = await self.repo.get_raw_with_configs(connection_id)
        executor = QueryExecutorFactory.get_executor(db_conn.type)
        return await executor.execute(db_conn, sql, query_id)
