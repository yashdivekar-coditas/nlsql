"""
Central import point for every SQLAlchemy model in the project.

Alembic's `--autogenerate` only sees tables whose model class has been
imported somewhere `alembic/env.py` touches. Importing every model once
here — instead of hand-patching alembic/env.py per module — means
`forge module <Name>` only has to add one line to this file to make a
new table autogenerate-visible.
"""

from src.core.db.base import Base
from src.modules.auth.models.user import User  # noqa: F401
from src.modules.connection.models import (  # noqa: F401
    Connection,
    ConnectionDirectConfig,
    ConnectionIndirectConfig,
    ConnectionLLMConfig,
)
from src.modules.query_job.models.query_job import QueryJob  # noqa: F401
from src.modules.schema_metadata.models.schema_metadata import (
    SchemaMetadata,  # noqa: F401
)
from src.modules.session.models.session import Session  # noqa: F401

# forge:model-imports (new module models register below this line — do not remove this marker)

__all__ = ["Base"]
