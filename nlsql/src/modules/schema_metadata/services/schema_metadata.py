import asyncio
from uuid import UUID

from src.core.exceptions import NotFoundError
from src.modules.connection.services.connection import ConnectionService

from ..exceptions import SchemaMetadataNotFoundError
from ..repositories.schema_metadata import SchemaMetadataRepository
from ..schemas.schema_metadata import SchemaMetadataResponse
from .ingestion import SchemaIngestionManager


class SchemaMetadataService:
    def __init__(self) -> None:
        self.repo = SchemaMetadataRepository()
        self.connection_svc = ConnectionService()

    async def get_by_connection_id(
        self, connection_id: UUID, user_id: UUID
    ) -> SchemaMetadataResponse:
        # Verify connection ownership
        await self.connection_svc.get_connection(connection_id, user_id)

        record = await self.repo.get_by_connection_and_user_or_none(
            connection_id, user_id
        )
        if not record:
            raise SchemaMetadataNotFoundError(f"For connection: {connection_id}")
        return SchemaMetadataResponse.model_validate(record)

    async def trigger_ingestion(
        self, connection_id: UUID, user_id: UUID
    ) -> SchemaMetadataResponse:
        # Verify connection ownership
        await self.connection_svc.get_connection(connection_id, user_id)

        # Ingestion concurrency guard: prevent spawning duplicate background tasks
        existing = await self.repo.get_by_connection_or_none(connection_id)
        if existing and existing.status == "ingesting":
            return SchemaMetadataResponse.model_validate(existing)

        res = await self.repo.initiate_ingestion(connection_id)

        # Schedule ingestion in the asyncio event loop.
        # create_task() is non-blocking: it queues the coroutine but does NOT
        # run it immediately. The event loop will only pick it up AFTER the
        # current request coroutine (and its get_db_session teardown) finishes,
        # meaning the DB transaction will already be committed by the time
        # run_async_ingestion opens its own fresh session and queries.
        asyncio.create_task(SchemaIngestionManager.run_async_ingestion(connection_id))

        return res

    async def verify_schema_metadata(
        self, connection_id: UUID, user_id: UUID, enrichment_json: dict | None = None
    ) -> SchemaMetadataResponse:
        # Verify connection ownership
        await self.connection_svc.get_connection(connection_id, user_id)

        try:
            return await self.repo.update_verification(connection_id, enrichment_json)
        except NotFoundError:
            raise SchemaMetadataNotFoundError(f"For connection: {connection_id}")

    async def update_schema(
        self,
        connection_id: UUID,
        user_id: UUID,
        tables_json: dict,
        enrichment_json: dict | None = None,
    ) -> SchemaMetadataResponse:
        # Verify connection ownership
        await self.connection_svc.get_connection(connection_id, user_id)
        return await self.repo.update_schema(
            connection_id, tables_json, enrichment_json
        )
