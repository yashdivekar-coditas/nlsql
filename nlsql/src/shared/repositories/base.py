from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import InstrumentedAttribute, joinedload

from src.core.db.session import db_session_var
from src.core.exceptions import BadRequestError, NotFoundError
from src.core.logger import LOGGER
from src.shared.mixins.audit import AuditMixin
from src.shared.schemas.base import BaseSchema, PaginationFilterSchema

ResourceModel = TypeVar("ResourceModel", bound=AuditMixin)
ResourceSchema = TypeVar("ResourceSchema", bound=BaseSchema)
ResourceCreateSchema = TypeVar("ResourceCreateSchema", bound=BaseSchema)


class BaseRepository(Generic[ResourceModel, ResourceSchema, ResourceCreateSchema]):
    filter_registry: dict[str, Callable[[Select, Any, Any], Select]] = {
        "ge": lambda s, c, v: s.where(c >= v),
        "gt": lambda s, c, v: s.where(c > v),
        "le": lambda s, c, v: s.where(c <= v),
        "lt": lambda s, c, v: s.where(c < v),
        "eq": lambda s, c, v: s.where(c == v),
        "ne": lambda s, c, v: s.where(c != v),
        "in": lambda s, c, v: s.where(c.in_(v)),
        "notin": lambda s, c, v: s.where(c.not_in(v)),
        "between": lambda s, c, v: s.where(c.between(*v)),
        "like": lambda s, c, v: s.where(c.like(f"%{v}%")),
        "notlike": lambda s, c, v: s.where(c.notlike(f"%{v}%")),
        "ilike": lambda s, c, v: s.where(c.ilike(f"%{v}%")),
        "notilike": lambda s, c, v: s.where(c.notilike(f"%{v}%")),
        "startswith": lambda s, c, v: s.where(c.startswith(v)),
        "endswith": lambda s, c, v: s.where(c.endswith(v)),
        "contains": lambda s, c, v: s.where(c.contains(v)),
    }

    def __init__(
        self,
        resource_model: type[ResourceModel],
        resource_schema: type[ResourceSchema],
        resource_create_schema: type[ResourceCreateSchema],
    ) -> None:
        self.resource_model = resource_model
        self.resource_schema = resource_schema
        self.resource_create_schema = resource_create_schema

    def _get_session(self):
        try:
            return db_session_var.get()
        except LookupError as exc:
            raise RuntimeError(
                "No database session in context. Ensure this call happens "
                "inside a request that depends on get_db_session()."
            ) from exc

    async def create_record(
        self, record_details: ResourceCreateSchema
    ) -> ResourceSchema:
        session = self._get_session()
        payload = record_details.model_dump(exclude_none=True, exclude_unset=True)
        new_record = self.resource_model(**payload)
        session.add(new_record)
        await session.flush()
        await session.refresh(new_record)
        LOGGER.info("Created %s (id=%s)", self.resource_model.__name__, new_record.id)
        return self.resource_schema.model_validate(new_record)

    async def update_record(
        self, record_id: UUID, record_details: BaseSchema
    ) -> ResourceSchema:
        session = self._get_session()
        record = await session.get(self.resource_model, record_id)
        if record is None or record.deleted_at is not None:
            raise NotFoundError(self.resource_model.__name__, record_id)

        payload = record_details.model_dump(exclude_none=True, exclude_unset=True)
        if not payload:
            raise BadRequestError("No update data provided.")

        for field, value in payload.items():
            if hasattr(record, field):
                setattr(record, field, value)

        await session.flush()
        await session.refresh(record)
        LOGGER.info("Updated %s (id=%s)", self.resource_model.__name__, record_id)
        return self.resource_schema.model_validate(record)

    async def remove_record(self, record_id: UUID, hard: bool = False) -> UUID:
        session = self._get_session()
        record = await session.get(self.resource_model, record_id)
        if record is None or (record.deleted_at is not None and not hard):
            raise NotFoundError(self.resource_model.__name__, record_id)

        if hard:
            await session.delete(record)
            LOGGER.info(
                "Hard-deleted %s (id=%s)", self.resource_model.__name__, record_id
            )
        else:
            record.deleted_at = func.now()
            await session.flush()
            LOGGER.info(
                "Soft-deleted %s (id=%s)", self.resource_model.__name__, record_id
            )
        return record_id

    async def _get_raw_record(
        self,
        record_id: UUID,
        load_relations: list[InstrumentedAttribute] | None = None,
        include_deleted: bool = False,
    ) -> ResourceModel:
        session = self._get_session()
        stmt = select(self.resource_model).where(self.resource_model.id == record_id)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            stmt = stmt.where(self.resource_model.deleted_at.is_(None))
        for rel in load_relations or []:
            stmt = stmt.options(joinedload(rel))
        record = (await session.execute(stmt)).scalars().first()
        if not record:
            raise NotFoundError(self.resource_model.__name__, record_id)
        return record

    async def _get_raw_record_by_filters(
        self,
        filters: PaginationFilterSchema,
        load_relations: list[InstrumentedAttribute] | None = None,
    ) -> ResourceModel | None:
        session = self._get_session()
        stmt = select(self.resource_model)
        include_deleted = bool(filters.include_deleted)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            stmt = stmt.where(self.resource_model.deleted_at.is_(None))
        stmt = self._apply_filters(stmt, filters, paginate=False)
        for rel in load_relations or []:
            stmt = stmt.options(joinedload(rel))
        return (await session.execute(stmt)).scalars().first()

    async def get_all_records(
        self,
        filters: PaginationFilterSchema | None = None,
        load_relations: list[InstrumentedAttribute] | None = None,
    ) -> list[ResourceSchema]:
        session = self._get_session()
        stmt: Select = select(self.resource_model)

        include_deleted = bool(filters and filters.include_deleted)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            stmt = stmt.where(self.resource_model.deleted_at.is_(None))

        if filters:
            stmt = self._apply_filters(stmt, filters)

        for rel in load_relations or []:
            stmt = stmt.options(joinedload(rel))

        rows = (await session.execute(stmt)).unique().scalars().all()
        return [self.resource_schema.model_validate(r) for r in rows]

    async def get_paginated_records(
        self,
        filters: PaginationFilterSchema,
        load_relations: list[InstrumentedAttribute] | None = None,
    ) -> dict[str, Any]:
        session = self._get_session()

        # 1. Base query for items
        stmt: Select = select(self.resource_model)
        include_deleted = bool(filters and filters.include_deleted)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            stmt = stmt.where(self.resource_model.deleted_at.is_(None))

        if filters:
            stmt = self._apply_filters(stmt, filters)

        for rel in load_relations or []:
            stmt = stmt.options(joinedload(rel))

        rows = (await session.execute(stmt)).unique().scalars().all()
        items = [self.resource_schema.model_validate(r) for r in rows]

        # 2. Count query for metadata
        count_stmt = select(func.count()).select_from(self.resource_model)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            count_stmt = count_stmt.where(self.resource_model.deleted_at.is_(None))

        if filters:
            count_stmt = self._apply_filters(count_stmt, filters, paginate=False)

        total = (await session.execute(count_stmt)).scalar() or 0
        page = filters.page_no or 1
        size = filters.size or 20
        pages = math.ceil(total / size) if total > 0 else 0

        return {
            "items": items,
            "meta": {
                "total": total,
                "size": size,
                "page": page,
                "pages": pages,
                "has_next": page < pages,
                "has_prev": page > 1,
            },
        }

    async def get_record_by_id(
        self,
        record_id: UUID,
        load_relations: list[InstrumentedAttribute] | None = None,
        include_deleted: bool = False,
    ) -> ResourceSchema:
        record = await self._get_raw_record(
            record_id, load_relations=load_relations, include_deleted=include_deleted
        )
        return self.resource_schema.model_validate(record)

    async def exists(self, filters: PaginationFilterSchema) -> bool:
        session = self._get_session()
        stmt = select(self.resource_model.id).limit(1)

        include_deleted = bool(filters.include_deleted)
        if not include_deleted and hasattr(self.resource_model, "deleted_at"):
            stmt = stmt.where(self.resource_model.deleted_at.is_(None))

        stmt = self._apply_filters(stmt, filters, paginate=False)
        result = await session.execute(stmt)
        return result.first() is not None

    def _apply_filters(
        self,
        statement: Select,
        filter_model: PaginationFilterSchema,
        paginate: bool = True,
    ) -> Select:
        for key, value in filter_model.model_dump(
            exclude={"page_no", "size", "include_deleted"}, exclude_none=True
        ).items():
            col_name, _, operator = key.rpartition("_")
            if not col_name or operator not in self.filter_registry:
                col_name, operator = key, "eq"

            column = getattr(self.resource_model, col_name, None)
            if column is None:
                raise BadRequestError(
                    f"Invalid filter field: {col_name!r} does not exist on "
                    f"{self.resource_model.__name__}."
                )
            statement = self.filter_registry[operator](statement, column, value)

        if paginate and filter_model.size and filter_model.page_no:
            offset = (filter_model.page_no - 1) * filter_model.size
            statement = statement.limit(filter_model.size).offset(offset)
        return statement
