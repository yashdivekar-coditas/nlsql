"""Declarative base. Every ORM model imports Base from here — never
from sqlalchemy.orm directly — so there's exactly one metadata registry
for Alembic to inspect."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
