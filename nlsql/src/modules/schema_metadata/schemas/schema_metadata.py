from typing import Literal
from uuid import UUID

from src.shared.schemas.base import BaseSchema, PaginationFilterSchema


class SchemaMetadataFilterSchema(PaginationFilterSchema):
    connection_id_eq: UUID | None = None
    status_eq: (
        Literal["ingesting", "awaiting_verification", "ready", "failed"] | None
    ) = None


class SchemaMetadataCreate(BaseSchema):
    connection_id: UUID
    status: Literal["ingesting", "awaiting_verification", "ready", "failed"] = (
        "ingesting"
    )
    tables_json: dict
    enrichment_json: dict | None = None
    profiling_json: dict | None = None
    relationship_graph_json: dict | None = None
    drift_checksum: str


class SchemaMetadataUpdate(BaseSchema):
    status: Literal["ingesting", "awaiting_verification", "ready", "failed"] | None = (
        None
    )
    tables_json: dict | None = None
    enrichment_json: dict | None = None
    profiling_json: dict | None = None
    relationship_graph_json: dict | None = None
    drift_checksum: str | None = None
    error_message: str | None = None


class SchemaMetadataResponse(BaseSchema):
    id: UUID
    connection_id: UUID
    status: Literal["ingesting", "awaiting_verification", "ready", "failed"]
    tables_json: dict
    enrichment_json: dict | None = None
    profiling_json: dict | None = None
    relationship_graph_json: dict | None = None
    drift_checksum: str
    error_message: str | None = None


class VerifySchemaRequest(BaseSchema):
    enrichment_json: dict | None = None


class UploadSchemaRequest(BaseSchema):
    tables_json: dict
    enrichment_json: dict | None = None
