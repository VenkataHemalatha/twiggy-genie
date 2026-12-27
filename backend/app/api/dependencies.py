"""Reusable authentication and database dependencies."""

from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import Base, get_db
from app.core.security import decode_access_token

USERS = Base.metadata.tables["users"]

bearer_scheme = HTTPBearer(auto_error=False)

DatabaseSession = Annotated[Session, Depends(get_db)]


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def authenticate_token(
    session: Session,
    token: str,
) -> dict:
    try:
        user_id, token_version = decode_access_token(token)
    except jwt.InvalidTokenError as error:
        raise unauthorized() from error

    user = (
        session.execute(select(USERS).where(USERS.c.id == user_id))
        .mappings()
        .one_or_none()
    )

    if user is None:
        raise unauthorized()

    if not user["is_active"]:
        raise unauthorized()

    if user["token_version"] != token_version:
        raise unauthorized()

    return dict(user)


def get_current_user(
    session: DatabaseSession,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> dict:
    if credentials is None:
        raise unauthorized()

    return authenticate_token(
        session,
        credentials.credentials,
    )


CurrentUser = Annotated[dict, Depends(get_current_user)]


def get_current_user_id(user: CurrentUser) -> UUID:
    return user["id"]


CurrentUserId = Annotated[
    UUID,
    Depends(get_current_user_id),
]
