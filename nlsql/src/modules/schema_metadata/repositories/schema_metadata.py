from uuid import UUID

from sqlalchemy import select

from src.core.exceptions import NotFoundError
from src.modules.connection.models.connection import Connection
from src.shared.repositories.base import BaseRepository

from ..models.schema_metadata import SchemaMetadata
from ..schemas.schema_metadata import (
    SchemaMetadataCreate,
    SchemaMetadataFilterSchema,
    SchemaMetadataResponse,
)


class SchemaMetadataRepository(
    BaseRepository[SchemaMetadata, SchemaMetadataResponse, SchemaMetadataCreate]
):
    def __init__(self) -> None:
        super().__init__(
            resource_model=SchemaMetadata,
            resource_schema=SchemaMetadataResponse,
            resource_create_schema=SchemaMetadataCreate,
        )

    async def get_by_id_and_user(
        self, schema_metadata_id: UUID, user_id: UUID
    ) -> SchemaMetadata:
        session = self._get_session()
        stmt = (
            select(SchemaMetadata)
            .join(Connection, Connection.id == SchemaMetadata.connection_id)
            .where(
                SchemaMetadata.id == schema_metadata_id,
                Connection.user_id == user_id,
                SchemaMetadata.deleted_at.is_(None),
            )
        )
        record = (await session.execute(stmt)).scalars().first()
        if not record:
            raise NotFoundError("SchemaMetadata", schema_metadata_id)
        return record

    async def get_by_connection_and_user_or_none(
        self, connection_id: UUID, user_id: UUID
    ) -> SchemaMetadata | None:
        session = self._get_session()
        stmt = (
            select(SchemaMetadata)
            .join(Connection, Connection.id == SchemaMetadata.connection_id)
            .where(
                SchemaMetadata.connection_id == connection_id,
                Connection.user_id == user_id,
                SchemaMetadata.deleted_at.is_(None),
            )
        )
        return (await session.execute(stmt)).scalars().first()

    async def get_all_by_user(self, user_id: UUID) -> list[SchemaMetadataResponse]:
        session = self._get_session()
        stmt = (
            select(SchemaMetadata)
            .join(Connection, Connection.id == SchemaMetadata.connection_id)
            .where(Connection.user_id == user_id, SchemaMetadata.deleted_at.is_(None))
        )
        records = (await session.execute(stmt)).scalars().all()
        return [SchemaMetadataResponse.model_validate(r) for r in records]

    async def get_by_connection_or_none(
        self, connection_id: UUID
    ) -> SchemaMetadata | None:
        return await self._get_raw_record_by_filters(
            SchemaMetadataFilterSchema(connection_id_eq=connection_id)
        )

    async def initiate_ingestion(self, connection_id: UUID) -> SchemaMetadataResponse:
        session = self._get_session()
        db_meta = await self.get_by_connection_or_none(connection_id)
        if not db_meta:
            db_meta = SchemaMetadata(
                connection_id=connection_id,
                status="ingesting",
                tables_json={},
                drift_checksum="",
            )
            session.add(db_meta)
            await session.flush()
        else:
            db_meta.status = "ingesting"
            await session.flush()

        await session.refresh(db_meta)
        return SchemaMetadataResponse.model_validate(db_meta)

    async def update_verification(
        self, connection_id: UUID, enrichment_json: dict | None = None
    ) -> SchemaMetadataResponse:
        session = self._get_session()
        db_meta = await self.get_by_connection_or_none(connection_id)
        if not db_meta:
            raise NotFoundError("SchemaMetadata", f"connection={connection_id}")

        if enrichment_json is not None:
            db_meta.enrichment_json = enrichment_json
        db_meta.status = "ready"

        await session.flush()
        await session.refresh(db_meta)
        return SchemaMetadataResponse.model_validate(db_meta)

    async def update_schema(
        self,
        connection_id: UUID,
        tables_json: dict,
        enrichment_json: dict | None = None,
    ) -> SchemaMetadataResponse:
        import hashlib
        import json

        session = self._get_session()
        db_meta = await self.get_by_connection_or_none(connection_id)

        serialized = json.dumps(tables_json, sort_keys=True)
        checksum = hashlib.sha256(serialized.encode()).hexdigest()

        if not db_meta:
            db_meta = SchemaMetadata(
                connection_id=connection_id,
                status="awaiting_verification",
                tables_json=tables_json,
                enrichment_json=enrichment_json or {},
                drift_checksum=checksum,
            )
            session.add(db_meta)
        else:
            db_meta.tables_json = tables_json
            if enrichment_json is not None:
                db_meta.enrichment_json = enrichment_json
            db_meta.status = "awaiting_verification"
            db_meta.drift_checksum = checksum

        await session.flush()
        await session.refresh(db_meta)
        return SchemaMetadataResponse.model_validate(db_meta)
