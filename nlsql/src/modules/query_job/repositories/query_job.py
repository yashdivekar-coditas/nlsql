from uuid import UUID

from src.core.exceptions import NotFoundError
from src.shared.repositories.base import BaseRepository

from ..models.query_job import QueryJob
from ..schemas.query_job import QueryJobCreate, QueryJobResponse


class QueryJobRepository(BaseRepository[QueryJob, QueryJobResponse, QueryJobCreate]):
    def __init__(self) -> None:
        super().__init__(
            resource_model=QueryJob,
            resource_schema=QueryJobResponse,
            resource_create_schema=QueryJobCreate,
        )

    async def create_job_record(
        self, session_id: UUID, user_id: UUID, question: str
    ) -> QueryJobResponse:
        session = self._get_session()
        db_job = QueryJob(
            session_id=session_id,
            user_id=user_id,
            natural_language_question=question,
            status="pending",
        )
        session.add(db_job)
        await session.flush()
        await session.refresh(db_job)
        return QueryJobResponse.model_validate(db_job)

    async def get_by_id_and_user(self, query_job_id: UUID, user_id: UUID) -> QueryJob:
        db_job = await self._get_raw_record(query_job_id)
        if db_job.user_id != user_id:
            raise NotFoundError("QueryJob", query_job_id)
        return db_job
