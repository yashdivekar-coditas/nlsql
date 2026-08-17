from uuid import UUID

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db.base import Base
from src.shared.mixins.audit import AuditMixin


class SchemaMetadata(Base, AuditMixin):
    __tablename__ = "schema_metadata"

    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("connections.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="ingesting"
    )  # "ingesting" | "awaiting_verification" | "ready" | "failed"
    tables_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    enrichment_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    profiling_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    relationship_graph_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    drift_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
