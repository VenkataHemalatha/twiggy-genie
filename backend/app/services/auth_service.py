"""Account registration, login and token revocation."""

from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

USERS = Base.metadata.tables["users"]
PROFILES = Base.metadata.tables["user_profiles"]

settings = get_settings()


def build_token_response(user: dict) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(
            user["id"],
            user["token_version"],
        ),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


def register_user(
    session: Session,
    request: RegisterRequest,
) -> TokenResponse:
    existing = session.scalar(select(USERS.c.id).where(USERS.c.email == request.email))

    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Email address is already registered.",
        )

    user_id = uuid4()

    try:
        user = (
            session.execute(
                insert(USERS)
                .values(
                    id=user_id,
                    email=request.email,
                    full_name=request.full_name,
                    password_hash=hash_password(request.password),
                    is_active=True,
                    is_eval_user=False,
                    token_version=0,
                )
                .returning(*USERS.c)
            )
            .mappings()
            .one()
        )

        session.execute(
            insert(PROFILES).values(
                user_id=user_id,
                diet="veg",
                city="Bengaluru",
                default_budget=Decimal("500.00"),
                version=1,
            )
        )

        result = build_token_response(dict(user))

        session.commit()

        return result

    except IntegrityError as error:
        session.rollback()

        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="Email address is already registered.",
            ) from error

        raise


def login_user(
    session: Session,
    request: LoginRequest,
) -> TokenResponse:
    user = (
        session.execute(
            select(USERS).where(
                USERS.c.email == request.email,
                USERS.c.is_eval_user.is_(False),
            )
        )
        .mappings()
        .one_or_none()
    )

    stored_hash = user["password_hash"] if user is not None else None

    valid = verify_password(
        request.password,
        stored_hash,
    )

    if user is None or not valid or not user["is_active"]:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return build_token_response(dict(user))


def revoke_user_tokens(
    session: Session,
    user_id: UUID,
) -> None:
    session.execute(
        update(USERS)
        .where(USERS.c.id == user_id)
        .values(
            token_version=USERS.c.token_version + 1,
        )
    )

    session.commit()
