"""Authenticated delivery address endpoints."""

from uuid import UUID

from fastapi import APIRouter, Response, status

from app.api.dependencies import (
    CurrentUserId,
    DatabaseSession,
)
from app.schemas.address import (
    AddressCreate,
    AddressResponse,
    AddressUpdate,
)
from app.services.address_service import (
    create_address,
    delete_address,
    get_address,
    list_addresses,
    set_default_address,
    update_address,
)

router = APIRouter(
    prefix="/addresses",
    tags=["Delivery Addresses"],
)


@router.get(
    "",
    response_model=list[AddressResponse],
)
def read_addresses(
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return list_addresses(
        session,
        user_id,
    )


@router.post(
    "",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_address(
    request: AddressCreate,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return create_address(
        session,
        user_id,
        request,
    )


@router.get(
    "/{address_id}",
    response_model=AddressResponse,
)
def read_address(
    address_id: UUID,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return get_address(
        session,
        user_id,
        address_id,
    )


@router.patch(
    "/{address_id}",
    response_model=AddressResponse,
)
def edit_address(
    address_id: UUID,
    request: AddressUpdate,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return update_address(
        session,
        user_id,
        address_id,
        request,
    )


@router.put(
    "/{address_id}/default",
    response_model=AddressResponse,
)
def select_default_address(
    address_id: UUID,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    return set_default_address(
        session,
        user_id,
        address_id,
    )


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def remove_address(
    address_id: UUID,
    session: DatabaseSession,
    user_id: CurrentUserId,
):
    delete_address(
        session,
        user_id,
        address_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
