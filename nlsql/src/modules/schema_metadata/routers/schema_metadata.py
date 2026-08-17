from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session
from src.modules.auth.dependencies import get_current_user
from src.modules.auth.schemas.auth import TokenPayload

from ..schemas.schema_metadata import (
    SchemaMetadataResponse,
    UploadSchemaRequest,
    VerifySchemaRequest,
)
from ..services.schema_metadata import SchemaMetadataService

router = APIRouter(prefix="/schema_metadatas", tags=["SchemaMetadata"])


def _service(_: AsyncSession = Depends(get_db_session)) -> SchemaMetadataService:
    return SchemaMetadataService()


@router.get(
    "/connections/{connection_id}",
    response_model=SchemaMetadataResponse,
    summary="Get Schema Metadata",
    description="Retrieve the ingested database schema structures, foreign key relationships, drift checksum, and semantic enrichment for a specific connection. Raises NotFoundError if connection or schema does not exist.",
    response_description="The schema metadata response detailing status, tables, and enrichment.",
)
async def get_schema_by_connection(
    connection_id: UUID,
    svc: SchemaMetadataService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> SchemaMetadataResponse:
    return await svc.get_by_connection_id(connection_id, user_id=current_user.sub)


@router.post(
    "/connections/{connection_id}/ingest",
    response_model=SchemaMetadataResponse,
    summary="Ingest Connection Schema",
    description="Trigger a background ingestion task to scan database metadata, catalog foreign keys, and perform LLM semantic enrichment. If ingestion is already active/completed, it prevents redundant ingestion tasks.",
    response_description="The schema metadata record showing the initialized 'ingesting' status.",
)
async def ingest_connection_schema(
    connection_id: UUID,
    svc: SchemaMetadataService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> SchemaMetadataResponse:
    return await svc.trigger_ingestion(connection_id, current_user.sub)


@router.post(
    "/connections/{connection_id}/verify",
    response_model=SchemaMetadataResponse,
    summary="Verify Schema Metadata",
    description="Approve and verify the awaiting schema enrichment JSON description. Updates the schema status from 'awaiting_verification' to 'ready' to allow NL-to-SQL query jobs.",
    response_description="The verified schema metadata with status set to 'ready'.",
)
async def verify_schema_metadata(
    connection_id: UUID,
    payload: VerifySchemaRequest,
    svc: SchemaMetadataService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> SchemaMetadataResponse:
    return await svc.verify_schema_metadata(
        connection_id, current_user.sub, payload.enrichment_json
    )


@router.post(
    "/connections/{connection_id}/schema",
    response_model=SchemaMetadataResponse,
    summary="Manual Upload Schema",
    description="Manually upload tables structure and business/column enrichments for a connection, bypassing background auto-ingestion. Sets metadata status to ready.",
    response_description="The manually configured schema metadata.",
)
async def upload_schema(
    connection_id: UUID,
    payload: UploadSchemaRequest,
    svc: SchemaMetadataService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> SchemaMetadataResponse:
    return await svc.update_schema(
        connection_id, current_user.sub, payload.tables_json, payload.enrichment_json
    )
