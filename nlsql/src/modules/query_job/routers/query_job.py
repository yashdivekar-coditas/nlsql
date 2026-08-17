from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session
from src.modules.auth.dependencies import get_current_user
from src.modules.auth.schemas.auth import TokenPayload

from ..schemas.query_job import QueryJobCreate, QueryJobResponse
from ..services.query_job import QueryJobService

router = APIRouter(prefix="/query_jobs", tags=["QueryJob"])


def _service(_: AsyncSession = Depends(get_db_session)) -> QueryJobService:
    return QueryJobService()


class QueryApproval(BaseModel):
    approved: bool


@router.get(
    "/{id}",
    response_model=QueryJobResponse,
    summary="Get Query Job Details",
    description="Retrieve the execution status, generated SQL, execution results, and final natural language answer for a specific query job ID.",
    response_description="The current state of the query job.",
)
async def get_query_job(
    id: UUID,
    svc: QueryJobService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> QueryJobResponse:
    return await svc.get_query_job(id, user_id=current_user.sub)


@router.post(
    "/",
    response_model=QueryJobResponse,
    status_code=201,
    summary="Submit NL Query Job",
    description="Start a LangGraph pipeline to translate a natural language question into a Postgres SQL statement, validate it, and execute it against the target database connection.",
    response_description="The initialized or final query job response.",
)
async def create_query_job(
    data: QueryJobCreate,
    svc: QueryJobService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> QueryJobResponse:
    return await svc.run_query_agent(data, user_id=current_user.sub)


@router.post(
    "/{id}/approve",
    response_model=QueryJobResponse,
    summary="Resolve Human-In-The-Loop Approval",
    description="Approve or reject a query job that is suspended at the 'human_approval' step awaiting validation resolution.",
    response_description="The resumed query job state after executing or rejecting.",
)
async def approve_query_job(
    id: UUID,
    data: QueryApproval,
    svc: QueryJobService = Depends(_service),
    current_user: TokenPayload = Depends(get_current_user),
) -> QueryJobResponse:
    return await svc.approve_query_job(
        id, approved=data.approved, user_id=current_user.sub
    )
