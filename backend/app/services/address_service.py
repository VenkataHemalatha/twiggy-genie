"""Delivery address management with strict ownership checks."""

from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import Base
from app.schemas.address import AddressCreate, AddressUpdate
from app.services.user_service import (
    invalidate_confirmations,
    lock_user,
)

ADDRESSES = Base.metadata.tables["addresses"]
CARTS = Base.metadata.tables["carts"]


def list_addresses(
    session: Session,
    user_id: UUID,
) -> list[dict]:
    rows = (
        session.execute(
            select(ADDRESSES)
            .where(
                ADDRESSES.c.user_id == user_id,
                ADDRESSES.c.is_active.is_(True),
            )
            .order_by(
                ADDRESSES.c.is_default.desc(),
                ADDRESSES.c.created_at,
            )
        )
        .mappings()
        .all()
    )

    return [dict(row) for row in rows]


def get_address(
    session: Session,
    user_id: UUID,
    address_id: UUID,
) -> dict:
    address = (
        session.execute(
            select(ADDRESSES).where(
                ADDRESSES.c.id == address_id,
                ADDRESSES.c.user_id == user_id,
                ADDRESSES.c.is_active.is_(True),
            )
        )
        .mappings()
        .one_or_none()
    )

    if address is None:
        raise HTTPException(
            status_code=404,
            detail="Address not found.",
        )

    return dict(address)


def clear_default_address(
    session: Session,
    user_id: UUID,
) -> None:
    session.execute(
        update(ADDRESSES)
        .where(
            ADDRESSES.c.user_id == user_id,
            ADDRESSES.c.is_default.is_(True),
        )
        .values(
            is_default=False,
            version=ADDRESSES.c.version + 1,
        )
    )


def create_address(
    session: Session,
    user_id: UUID,
    request: AddressCreate,
) -> dict:
    lock_user(session, user_id)

    existing_default = session.scalar(
        select(ADDRESSES.c.id).where(
            ADDRESSES.c.user_id == user_id,
            ADDRESSES.c.is_default.is_(True),
            ADDRESSES.c.is_active.is_(True),
        )
    )

    make_default = request.is_default or existing_default is None

    if make_default:
        clear_default_address(
            session,
            user_id,
        )

    values = request.model_dump()
    values["is_default"] = make_default

    address = (
        session.execute(
            insert(ADDRESSES)
            .values(
                id=uuid4(),
                user_id=user_id,
                is_active=True,
                version=1,
                **values,
            )
            .returning(*ADDRESSES.c)
        )
        .mappings()
        .one()
    )

    if make_default:
        invalidate_confirmations(
            session,
            user_id,
        )

    result = dict(address)

    session.commit()

    return result


def update_address(
    session: Session,
    user_id: UUID,
    address_id: UUID,
    request: AddressUpdate,
) -> dict:
    lock_user(session, user_id)

    previous = get_address(
        session,
        user_id,
        address_id,
    )

    values = request.model_dump(exclude_unset=True)

    changes = {key: value for key, value in values.items() if previous[key] != value}

    if changes:
        session.execute(
            update(ADDRESSES)
            .where(
                ADDRESSES.c.id == address_id,
                ADDRESSES.c.user_id == user_id,
            )
            .values(
                **changes,
                version=ADDRESSES.c.version + 1,
            )
        )

        invalidate_confirmations(
            session,
            user_id,
        )

    result = get_address(
        session,
        user_id,
        address_id,
    )

    session.commit()

    return result


def set_default_address(
    session: Session,
    user_id: UUID,
    address_id: UUID,
) -> dict:
    lock_user(session, user_id)

    address = get_address(
        session,
        user_id,
        address_id,
    )

    if not address["is_default"]:
        clear_default_address(
            session,
            user_id,
        )

        session.execute(
            update(ADDRESSES)
            .where(
                ADDRESSES.c.id == address_id,
                ADDRESSES.c.user_id == user_id,
            )
            .values(
                is_default=True,
                version=ADDRESSES.c.version + 1,
            )
        )

        invalidate_confirmations(
            session,
            user_id,
        )

    result = get_address(
        session,
        user_id,
        address_id,
    )

    session.commit()

    return result


def delete_address(
    session: Session,
    user_id: UUID,
    address_id: UUID,
) -> None:
    lock_user(session, user_id)

    address = get_address(
        session,
        user_id,
        address_id,
    )

    session.execute(
        update(ADDRESSES)
        .where(
            ADDRESSES.c.id == address_id,
            ADDRESSES.c.user_id == user_id,
        )
        .values(
            is_active=False,
            is_default=False,
            version=ADDRESSES.c.version + 1,
        )
    )

    # Clear references from active carts only.
    # Historical orders and converted carts remain unchanged.
    session.execute(
        update(CARTS)
        .where(
            CARTS.c.user_id == user_id,
            CARTS.c.address_id == address_id,
            CARTS.c.status == "active",
        )
        .values(
            address_id=None,
            version=CARTS.c.version + 1,
        )
    )

    if address["is_default"]:
        replacement_id = session.scalar(
            select(ADDRESSES.c.id)
            .where(
                ADDRESSES.c.user_id == user_id,
                ADDRESSES.c.is_active.is_(True),
            )
            .order_by(
                ADDRESSES.c.created_at,
                ADDRESSES.c.id,
            )
            .limit(1)
        )

        if replacement_id is not None:
            session.execute(
                update(ADDRESSES)
                .where(
                    ADDRESSES.c.id == replacement_id,
                    ADDRESSES.c.user_id == user_id,
                )
                .values(
                    is_default=True,
                    version=ADDRESSES.c.version + 1,
                )
            )

    invalidate_confirmations(
        session,
        user_id,
    )

    session.commit()
