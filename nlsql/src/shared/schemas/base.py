from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )


class PaginationFilterSchema(BaseSchema):
    page_no: int | None = 1
    size: int | None = 20
    id: UUID | None = None
    include_deleted: bool = False


class PaginationMetadata(BaseSchema):
    total: int
    size: int
    page: int
    pages: int
    has_next: bool
    has_prev: bool


class PaginatedResponse(BaseSchema, Generic[T]):
    items: list[T]
    meta: PaginationMetadata
