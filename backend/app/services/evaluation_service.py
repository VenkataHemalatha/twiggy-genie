"""Provision isolated evaluation accounts and bearer tokens."""

from decimal import Decimal
from uuid import uuid4

from sqlalchemy import insert
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import Base
from app.core.security import create_access_token
from app.schemas.evaluation import (
    EvaluationTokenRequest,
    EvaluationTokenResponse,
)
from app.services.user_service import replace_user_allergens

USERS = Base.metadata.tables["users"]
PROFILES = Base.metadata.tables["user_profiles"]
ADDRESSES = Base.metadata.tables["addresses"]

# Deterministic simulated delivery locations.
# These are not real user addresses.
CITY_COORDINATES = {
    "Bengaluru": ("12.971600", "77.594600"),
    "Mumbai": ("19.076000", "72.877700"),
    "Delhi": ("28.613900", "77.209000"),
    "Hyderabad": ("17.385000", "78.486700"),
    "Chennai": ("13.082700", "80.270700"),
    "Pune": ("18.520400", "73.856700"),
}


def create_evaluation_user(
    session: Session,
    request: EvaluationTokenRequest,
) -> EvaluationTokenResponse:
    user_id = uuid4()

    latitude, longitude = CITY_COORDINATES[request.city]

    session.execute(
        insert(USERS).values(
            id=user_id,
            email=f"eval-{user_id.hex}@example.invalid",
            full_name="Evaluation User",
            password_hash=None,
            is_active=True,
            is_eval_user=True,
            token_version=0,
        )
    )

    session.execute(
        insert(PROFILES).values(
            user_id=user_id,
            diet=request.diet,
            city=request.city,
            default_budget=request.budget,
            version=1,
        )
    )

    replace_user_allergens(
        session,
        user_id,
        request.allergens,
    )

    session.execute(
        insert(ADDRESSES).values(
            id=uuid4(),
            user_id=user_id,
            label="Evaluation Address",
            recipient_name="Evaluation User",
            address_line1="Simulated delivery location",
            city=request.city,
            latitude=Decimal(latitude),
            longitude=Decimal(longitude),
            is_default=True,
            is_active=True,
            version=1,
        )
    )

    token = create_access_token(
        user_id,
        token_version=0,
    )

    session.commit()

    return EvaluationTokenResponse(
        token=token,
    )
