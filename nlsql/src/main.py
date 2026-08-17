"""
Application entry point.

This is the only file that imports src.api.router — every module
router flows through there, which keeps main.py itself free of
per-module imports and avoids circular-import foot-guns.

Run with:
    uv run uvicorn src.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.router import api_router
from src.core.config import settings
from src.core.exceptions import CustomException
from src.core.logger import LOGGER


@asynccontextmanager
async def lifespan(app: FastAPI):
    LOGGER.info("Starting %s (env=%s) …", settings.APP_NAME, settings.ENV)
    yield
    LOGGER.info("Shutting down %s …", settings.APP_NAME)
    from src.modules.connection.services.execution_factory import (
        DirectQueryExecutor,
        IndirectQueryExecutor,
    )

    await DirectQueryExecutor.dispose_all()
    await IndirectQueryExecutor.dispose_client()


app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=settings.ALLOWED_METHODS,
    allow_headers=settings.ALLOWED_HEADERS,
)

from src.core.middleware.rate_limit import RateLimitMiddleware

app.add_middleware(RateLimitMiddleware, max_requests=100, window_seconds=60)


@app.exception_handler(CustomException)
async def custom_exception_handler(
    request: Request, exc: CustomException
) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [
        {"field": " -> ".join(str(loc) for loc in e["loc"]), "message": e["msg"]}
        for e in exc.errors()
    ]
    LOGGER.warning("Validation error on %s: %s", request.url, errors)
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    LOGGER.exception("Unhandled error on %s: %s", request.url, str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please check application logs."
        },
    )


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {"status": "ok", "app": settings.APP_NAME}


app.include_router(api_router)
