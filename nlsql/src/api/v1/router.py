"""
v1 router aggregator.

Every domain module's router gets included here. `forge module <Name>`
patches this file automatically (see forge's patch_v1_router hook) —
the two marker comments below are where it inserts new lines, so don't
remove them.
"""

from fastapi import APIRouter

from src.modules.auth.routers.auth import router as auth_router
from src.modules.auth.routers.user import router as user_router
from src.modules.connection.routers.connection import router as connection_router
from src.modules.query_job.routers.query_job import router as query_job_router
from src.modules.schema_metadata.routers.schema_metadata import (
    router as schema_metadata_router,
)
from src.modules.session.routers.session import router as session_router

# forge:module-imports (do not remove — new modules register here)

v1_router = APIRouter(prefix="/v1")

v1_router.include_router(auth_router)
v1_router.include_router(user_router)
v1_router.include_router(connection_router)
v1_router.include_router(session_router)
v1_router.include_router(schema_metadata_router)
v1_router.include_router(query_job_router)
# forge:module-includes (do not remove — new modules register here)
