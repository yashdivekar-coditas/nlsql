"""
AuditMixin — UUID primary key, timestamps, and a soft-delete marker.

Kept as a mixin (not folded into Base) so it stays opt-in: every domain
model in this codebase inherits `(Base, AuditMixin)` explicitly, making
the audit contract visible at the model definition instead of implicit
in the base class.

Soft delete convention: `deleted_at IS NULL` means "alive". Repository
reads filter it out by default; writes never physically DELETE a row
unless a caller explicitly asks for a hard delete.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class AuditMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        default=uuid.uuid4,
        primary_key=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
