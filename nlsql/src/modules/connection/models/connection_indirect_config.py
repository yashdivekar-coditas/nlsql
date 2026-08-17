from uuid import UUID

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.db.base import Base


class ConnectionIndirectConfig(Base):
    __tablename__ = "connection_indirect_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, index=True)
    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("connections.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    callback_url: Mapped[str] = mapped_column(String(512), nullable=False)
    encrypted_auth_token: Mapped[str | None] = mapped_column(String(512), nullable=True)

    connection = relationship("Connection", back_populates="indirect_config")
