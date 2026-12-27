"""User preferences and allergen catalogue endpoints."""

from fastapi import APIRouter

from app.api.dependencies import (
    CurrentUserId,
    DatabaseSession,
)
from app.schemas.user import (
    AllergenResponse,
    PreferenceRequest,
    PreferenceResponse,
)
from app.services.user_service import (
    get_preferences,
    list_allergens,
    update_preferences,
)

router = APIRouter(
    tags=["User Preferences"],
)


@router.get(
    "/users/me/preferences",
    response_model=PreferenceResponse,
)
def read_preferences(
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return get_preferences(
        session,
        user_id,
    )


@router.put(
    "/users/me/preferences",
    response_model=PreferenceResponse,
)
def save_preferences(
    request: PreferenceRequest,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return update_preferences(
        session,
        user_id,
        request,
    )


@router.get(
    "/allergens",
    response_model=list[AllergenResponse],
)
def allergens(
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return list_allergens(session)
