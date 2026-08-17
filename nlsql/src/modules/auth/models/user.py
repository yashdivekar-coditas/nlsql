from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db.base import Base
from src.shared.constants import RoleEnum
from src.shared.mixins.audit import AuditMixin


class User(Base, AuditMixin):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    hashed_password: Mapped[str] = mapped_column(String(512), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(
        Enum(RoleEnum, native_enum=False), nullable=False, default=RoleEnum.USER
    )
