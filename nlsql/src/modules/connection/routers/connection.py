from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session
from src.modules.auth.dependencies import get_current_user
from src.modules.auth.schemas.auth import TokenPayload

from ..schemas.connection import (
    ConnectionCreate,
    ConnectionFilterSchema,
    ConnectionResponse,
    ConnectionUpdate,
)
from ..services.connection import ConnectionService

router = APIRouter(prefix="/connections", tags=["Connection"])


def _service(_: AsyncSession = Depends(get_db_session)) -> ConnectionService:
    return ConnectionService()


@router.get(
    "/",
    response_model=list[ConnectionResponse],
    summary="List Connections",
    description="Retrieve a list of database connections owned by the authenticated user. Includes direct configurations, indirect configurations, and LLM roles.",
    response_description="A list of connection configurations.",
)
async def list_connections(
    filters: ConnectionFilterSchema = Depends(),
    svc: ConnectionService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> list[ConnectionResponse]:
    return await svc.list_connections(user_id=current_user.sub, filters=filters)


@router.get(
    "/{id}",
    response_model=ConnectionResponse,
    summary="Get Connection Details",
    description="Retrieve the configuration details for a specific connection ID owned by the user. Raises NotFoundError if the connection is not owned by the user.",
    response_description="The matching connection configuration details.",
)
async def get_connection(
    id: UUID,
    svc: ConnectionService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> ConnectionResponse:
    return await svc.get_connection(id, user_id=current_user.sub)


@router.post(
    "/",
    response_model=ConnectionResponse,
    status_code=201,
    summary="Create Connection",
    description="Register a new database connection (either 'direct' PostgreSQL connection parameters or 'indirect' webhook configuration). Automatically triggers a background schema metadata ingestion task.",
    response_description="The registered connection details.",
)
async def create_connection(
    data: ConnectionCreate,
    svc: ConnectionService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> ConnectionResponse:
    conn_res = await svc.create_connection(data, user_id=current_user.sub)

    # Trigger ingestion — uses asyncio.create_task internally so it runs
    # after this request's DB transaction is committed by get_db_session.
    from src.modules.schema_metadata.services.schema_metadata import (
        SchemaMetadataService,
    )

    schema_svc = SchemaMetadataService()
    await schema_svc.trigger_ingestion(conn_res.id, current_user.sub)

    return conn_res


@router.patch(
    "/{id}",
    response_model=ConnectionResponse,
    summary="Update Connection",
    description="Modify connection details (host, port, credentials, callback URL, LLM overrides). Automatically invalidates cached engines on success.",
    response_description="The updated connection details.",
)
async def update_connection(
    id: UUID,
    data: ConnectionUpdate,
    svc: ConnectionService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> ConnectionResponse:
    return await svc.update_connection(id, data, user_id=current_user.sub)


@router.delete(
    "/{id}",
    status_code=204,
    summary="Delete Connection",
    description="Remove a database connection configuration and hard delete related Direct/Indirect/LLM configuration tables. Automatically invalidates cached engines.",
    response_description="No content response.",
)
async def delete_connection(
    id: UUID,
    svc: ConnectionService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> None:
    await svc.delete_connection(id, user_id=current_user.sub)
