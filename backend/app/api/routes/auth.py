"""Authentication API endpoints."""

from fastapi import APIRouter, status

from app.api.dependencies import (
    CurrentUser,
    CurrentUserId,
    DatabaseSession,
)
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    login_user,
    register_user,
    revoke_user_tokens,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    session: DatabaseSession,
):
    return register_user(
        session,
        request,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    session: DatabaseSession,
):
    return login_user(
        session,
        request,
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
def current_user(user: CurrentUser):
    return user


@router.post(
    "/logout",
    response_model=MessageResponse,
)
def logout(
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    revoke_user_tokens(
        session,
        user_id,
    )

    return MessageResponse(
        message="Successfully logged out.",
    )
