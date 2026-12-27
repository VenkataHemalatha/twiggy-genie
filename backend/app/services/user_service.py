"""User preferences and allergen restriction management."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import Base
from app.schemas.user import PreferenceRequest, PreferenceResponse

USERS = Base.metadata.tables["users"]
PROFILES = Base.metadata.tables["user_profiles"]
ALLERGENS = Base.metadata.tables["allergens"]
USER_ALLERGENS = Base.metadata.tables["user_allergens"]
CONFIRMATIONS = Base.metadata.tables["order_confirmations"]


def lock_user(session: Session, user_id: UUID) -> None:
    result = session.scalar(
        select(USERS.c.id).where(USERS.c.id == user_id).with_for_update()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )


def invalidate_confirmations(
    session: Session,
    user_id: UUID,
) -> None:
    session.execute(
        update(CONFIRMATIONS)
        .where(
            CONFIRMATIONS.c.user_id == user_id,
            CONFIRMATIONS.c.status == "pending",
        )
        .values(status="invalidated")
    )


def list_allergens(session: Session) -> list[dict]:
    return [
        dict(row)
        for row in session.execute(
            select(ALLERGENS).order_by(ALLERGENS.c.code)
        ).mappings()
    ]


def resolve_allergen_ids(
    session: Session,
    codes: list[str],
) -> list[int]:
    if not codes:
        return []

    rows = (
        session.execute(
            select(
                ALLERGENS.c.id,
                ALLERGENS.c.code,
            ).where(ALLERGENS.c.code.in_(codes))
        )
        .mappings()
        .all()
    )

    if {row["code"] for row in rows} != set(codes):
        raise HTTPException(
            status_code=422,
            detail="Unsupported allergen restriction.",
        )

    return [row["id"] for row in rows]


def replace_user_allergens(
    session: Session,
    user_id: UUID,
    codes: list[str],
) -> None:
    allergen_ids = resolve_allergen_ids(
        session,
        codes,
    )

    session.execute(delete(USER_ALLERGENS).where(USER_ALLERGENS.c.user_id == user_id))

    if allergen_ids:
        session.execute(
            insert(USER_ALLERGENS),
            [
                {
                    "user_id": user_id,
                    "allergen_id": allergen_id,
                }
                for allergen_id in allergen_ids
            ],
        )


def get_preferences(
    session: Session,
    user_id: UUID,
) -> PreferenceResponse:
    profile = (
        session.execute(select(PROFILES).where(PROFILES.c.user_id == user_id))
        .mappings()
        .one_or_none()
    )

    if profile is None:
        raise HTTPException(
            status_code=404,
            detail="User profile not found.",
        )

    codes = (
        session.execute(
            select(ALLERGENS.c.code)
            .join(
                USER_ALLERGENS,
                USER_ALLERGENS.c.allergen_id == ALLERGENS.c.id,
            )
            .where(USER_ALLERGENS.c.user_id == user_id)
            .order_by(ALLERGENS.c.code)
        )
        .scalars()
        .all()
    )

    return PreferenceResponse(
        user_id=user_id,
        diet=profile["diet"],
        city=profile["city"],
        default_budget=profile["default_budget"],
        version=profile["version"],
        allergens=list(codes),
    )


def update_preferences(
    session: Session,
    user_id: UUID,
    request: PreferenceRequest,
) -> PreferenceResponse:
    lock_user(session, user_id)

    previous = get_preferences(
        session,
        user_id,
    )

    changes = (
        previous.diet != request.diet
        or previous.city != request.city
        or previous.default_budget != request.default_budget
        or previous.allergens != sorted(request.allergens)
    )

    if changes:
        session.execute(
            update(PROFILES)
            .where(PROFILES.c.user_id == user_id)
            .values(
                diet=request.diet,
                city=request.city,
                default_budget=request.default_budget,
                version=PROFILES.c.version + 1,
            )
        )

        replace_user_allergens(
            session,
            user_id,
            request.allergens,
        )

        invalidate_confirmations(
            session,
            user_id,
        )

    result = get_preferences(
        session,
        user_id,
    )

    session.commit()

    return result
