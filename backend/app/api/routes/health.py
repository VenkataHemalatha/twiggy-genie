from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.database import check_database_connection

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: Literal["healthy"]
    service: str
    version: str


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["connected", "unavailable"]


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application liveness check",
)
def health_check() -> HealthResponse:
    settings = get_settings()

    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Application readiness check",
    responses={
        503: {
            "model": ReadinessResponse,
            "description": "Database unavailable",
        }
    },
)
def readiness_check(
    response: Response,
) -> ReadinessResponse:

    if check_database_connection():
        return ReadinessResponse(
            status="ready",
            database="connected",
        )

    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="not_ready",
        database="unavailable",
    )
