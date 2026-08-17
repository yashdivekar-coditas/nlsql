from uuid import UUID

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.db.base import Base
from src.shared.mixins.audit import AuditMixin


class Connection(Base, AuditMixin):
    __tablename__ = "connections"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="direct"
    )  # "direct" | "indirect"
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )

    # Relationships
    direct_config = relationship(
        "ConnectionDirectConfig",
        back_populates="connection",
        uselist=False,
        cascade="all, delete-orphan",
    )
    indirect_config = relationship(
        "ConnectionIndirectConfig",
        back_populates="connection",
        uselist=False,
        cascade="all, delete-orphan",
    )
    llm_configs = relationship(
        "ConnectionLLMConfig",
        back_populates="connection",
        cascade="all, delete-orphan",
    )
