from typing import Literal
from uuid import UUID

from src.shared.schemas.base import BaseSchema, PaginationFilterSchema


class UserFilterSchema(PaginationFilterSchema):
    email_ilike: str | None = None
    role_eq: Literal["super_admin", "admin", "user"] | None = None


class UserRegister(BaseSchema):
    name: str
    email: str
    password: str


class UserUpdate(BaseSchema):
    name: str | None = None


class UserRoleUpdate(BaseSchema):
    role: Literal["super_admin", "admin", "user"]


class UserResponse(BaseSchema):
    id: UUID
    name: str
    email: str
    role: Literal["super_admin", "admin", "user"]
