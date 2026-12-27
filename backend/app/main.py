import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    addresses,
    auth,
    evaluation,
    users,
)
from app.api.routes.health import router as health_router
from app.core.config import get_settings
from app.core.database import dispose_database_engine

settings = get_settings()


logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format=("%(asctime)s | %(levelname)s | %(name)s | %(message)s"),
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(
    application: FastAPI,
) -> AsyncIterator[None]:

    logger.info(
        "%s version %s starting",
        settings.app_name,
        settings.app_version,
    )

    logger.info(
        "Application environment: %s",
        settings.app_env,
    )

    try:
        yield

    finally:
        dispose_database_engine()

        logger.info(
            "%s shutting down",
            settings.app_name,
        )


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "AI-powered food commerce platform providing "
        "restaurant discovery, menu management, carts, "
        "orders and secure MCP integration."
    ),
    debug=(settings.debug and not settings.is_production),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
    ],
)


app.include_router(health_router)


@app.get("/", tags=["Application"])
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "readiness": "/ready",
    }


app.include_router(
    auth.router,
    prefix=settings.api_prefix,
)

app.include_router(
    users.router,
    prefix=settings.api_prefix,
)

app.include_router(
    addresses.router,
    prefix=settings.api_prefix,
)

app.include_router(
    evaluation.router,
    prefix=settings.api_prefix,
)
