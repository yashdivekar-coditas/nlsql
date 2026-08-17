"""
Schema contract for the QueryJob module.

  QueryJobFilterSchema — filter + pagination for list endpoints.
    Add typed fields named `<column>_<operator>` (e.g. `name_ilike`) —
    BaseRepository picks the operator off the field-name suffix.
  QueryJobCreate   — payload to create a new QueryJob.
  QueryJobUpdate   — partial update payload (all fields optional).
  QueryJobResponse — what the API returns to callers.
"""

from uuid import UUID

from src.shared.schemas.base import BaseSchema, PaginationFilterSchema


class QueryJobFilterSchema(PaginationFilterSchema):
    session_id_eq: UUID | None = None
    status_eq: str | None = None
    user_id_eq: UUID | None = None


class QueryJobCreate(BaseSchema):
    session_id: UUID
    natural_language_question: str


class QueryJobUpdate(BaseSchema):
    generated_sql: str | None = None
    execution_result_json: dict | None = None
    final_response: str | None = None
    status: str | None = None
    retry_count: int | None = None


class QueryJobResponse(BaseSchema):
    id: UUID
    session_id: UUID
    natural_language_question: str
    generated_sql: str | None = None
    execution_result_json: dict | None = None
    final_response: str | None = None
    status: str
    retry_count: int
