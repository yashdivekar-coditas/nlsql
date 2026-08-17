from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.db.base import Base


class ConnectionLLMConfig(Base):
    __tablename__ = "connection_llm_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("connections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_role: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "default" | "generator" | "validator" | "summarizer"
    provider: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "openai" | "gemini" | "anthropic"
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    encrypted_api_key: Mapped[str] = mapped_column(String(512), nullable=False)

    connection = relationship("Connection", back_populates="llm_configs")

    __table_args__ = (
        UniqueConstraint(
            "connection_id", "agent_role", name="uq_connection_agent_role"
        ),
    )
