from uuid import UUID

from src.core.config import settings
from src.core.exceptions import BadRequestError, NotFoundError
from src.core.logger import LOGGER
from src.modules.connection.repositories.connection import ConnectionRepository
from src.modules.query_job.agent.graph import query_agent_graph
from src.modules.schema_metadata.exceptions import SchemaNotReadyError
from src.modules.schema_metadata.repositories.schema_metadata import (
    SchemaMetadataRepository,
)
from src.modules.session.services.session import SessionService

from ..repositories.query_job import QueryJobRepository
from ..schemas.query_job import (
    QueryJobCreate,
    QueryJobResponse,
    QueryJobUpdate,
)


class QueryJobService:
    def __init__(self) -> None:
        self.repo = QueryJobRepository()
        self.session_svc = SessionService()
        self.connection_repo = ConnectionRepository()
        self.metadata_repo = SchemaMetadataRepository()

    async def get_query_job(
        self, query_job_id: UUID, user_id: UUID
    ) -> QueryJobResponse:
        db_job = await self.repo.get_by_id_and_user(query_job_id, user_id)
        return QueryJobResponse.model_validate(db_job)

    async def create_query_job(
        self, data: QueryJobCreate, user_id: UUID
    ) -> QueryJobResponse:
        LOGGER.info("Creating query_job for session: %s", data.session_id)
        # Verify session exists and belongs to the user
        await self.session_svc.get_session(data.session_id, user_id)
        return await self.repo.create_job_record(
            data.session_id, user_id, data.natural_language_question
        )

    async def run_query_agent(
        self, data: QueryJobCreate, user_id: UUID
    ) -> QueryJobResponse:
        """Create a query job, load connection parameters, check schema status, and execute graph."""
        # 1. Create a pending query job
        job_res = await self.create_query_job(data, user_id)
        job_id = job_res.id

        session_info = await self.session_svc.get_session(data.session_id, user_id)

        # 2. Load connection details via ConnectionRepository
        db_conn = await self.connection_repo.get_raw_with_configs(
            session_info.connection_id
        )

        # 3. Check schema readiness status via SchemaMetadataRepository
        db_meta = await self.metadata_repo.get_by_connection_or_none(db_conn.id)
        if not db_meta:
            raise NotFoundError("SchemaMetadata", db_conn.id)
        if db_meta.status != "ready":
            raise SchemaNotReadyError(db_conn.id)

        # 4. Build overrides (contain user-level config/model overrides, keys resolved dynamically in resolve_llm)
        overrides = dict(session_info.config_overrides_json or {})

        initial_state = {
            "session_id": str(session_info.id),
            "connection_id": str(session_info.connection_id),
            "original_question": data.natural_language_question,
            "conversation_history": list(session_info.conversation_history_json or [])[
                -settings.MAX_HISTORY_TURNS :
            ],
            "schema_context": "",
            "generated_sql": None,
            "query_history": [],
            "retry_count": 0,
            "execution_result": None,
            "final_answer": None,
            "status": "pending",
            "config_overrides": overrides,
        }

        config = {"configurable": {"thread_id": str(session_info.id)}}
        LOGGER.info("Invoking LangGraph pipeline for query job %s", job_id)

        try:
            final_state = await query_agent_graph.ainvoke(initial_state, config=config)
            return await self._persist_final_state(job_id, final_state, config)
        except Exception as exc:
            LOGGER.exception("LangGraph execution failed for job %s", job_id)
            # The request-scoped session is shared with LangGraph nodes.
            # When ainvoke throws, that session's transaction is invalid — we
            # cannot reuse it.  Open a fresh session just to persist the failure.
            from src.core.db.session import async_session_factory, db_session_var

            async with async_session_factory() as fail_session:
                token = db_session_var.set(fail_session)
                try:
                    await self.repo.update_record(
                        job_id,
                        QueryJobUpdate(status="failed", final_response=str(exc)),
                    )
                    await fail_session.commit()
                finally:
                    db_session_var.reset(token)
            raise

    async def approve_query_job(
        self, query_job_id: UUID, approved: bool, user_id: UUID
    ) -> QueryJobResponse:
        """Approve or reject a query job that is suspended at the human_approval interrupt."""
        job_res = await self.repo.get_record_by_id(query_job_id)
        if job_res.status != "awaiting_approval":
            raise BadRequestError(
                f"Query job is not awaiting approval (current status: {job_res.status})."
            )

        # Verify session ownership
        await self.session_svc.get_session(job_res.session_id, user_id)

        config = {"configurable": {"thread_id": str(job_res.session_id)}}
        status = "pending" if approved else "rejected"
        LOGGER.info("Human approval resolution for job %s: %s", query_job_id, status)

        await query_agent_graph.update_state(
            config, {"status": status}, as_node="human_approval"
        )

        try:
            final_state = await query_agent_graph.ainvoke(None, config=config)
            return await self._persist_final_state(query_job_id, final_state, config)
        except Exception as exc:
            LOGGER.exception(
                "LangGraph approval execution failed for job %s", query_job_id
            )
            from src.core.db.session import async_session_factory, db_session_var

            async with async_session_factory() as fail_session:
                token = db_session_var.set(fail_session)
                try:
                    await self.repo.update_record(
                        query_job_id,
                        QueryJobUpdate(status="failed", final_response=str(exc)),
                    )
                    await fail_session.commit()
                finally:
                    db_session_var.reset(token)
            raise

    async def _persist_final_state(
        self, job_id: UUID, final_state: dict, config: dict
    ) -> QueryJobResponse:
        status = final_state.get("status", "failed")
        sql = final_state.get("generated_sql")
        result_json = final_state.get("execution_result")
        answer = final_state.get("final_answer")
        retries = final_state.get("retry_count", 0)

        current_state_info = await query_agent_graph.aget_state(config)
        if current_state_info.next:
            status = "awaiting_approval"
            LOGGER.info("Query job %s requires human-in-the-loop approval.", job_id)

        update_data = QueryJobUpdate(
            generated_sql=sql,
            execution_result_json=result_json,
            final_response=answer,
            status=status,
            retry_count=retries,
        )
        db_record = await self.repo.update_record(job_id, update_data)
        return QueryJobResponse.model_validate(db_record)
