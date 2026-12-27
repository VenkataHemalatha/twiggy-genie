"""Public challenge evaluation token endpoint."""

from fastapi import APIRouter

from app.api.dependencies import DatabaseSession
from app.schemas.evaluation import (
    EvaluationTokenRequest,
    EvaluationTokenResponse,
)
from app.services.evaluation_service import (
    create_evaluation_user,
)

router = APIRouter(
    prefix="/eval",
    tags=["Evaluation"],
)


@router.post(
    "/token",
    response_model=EvaluationTokenResponse,
)
def evaluation_token(
    request: EvaluationTokenRequest,
    session: DatabaseSession,
):
    return create_evaluation_user(
        session,
        request,
    )
