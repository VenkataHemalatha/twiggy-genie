"""Server-side order preview and confirmation records."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import (
    ConfirmationStatus,
    enum_sql_values,
)
from app.models.mixins import (
    CreatedAtMixin,
    UUIDPrimaryKeyMixin,
)


class OrderConfirmation(
    UUIDPrimaryKeyMixin,
    CreatedAtMixin,
    Base,
):
    """A time-limited, single-use order preview."""

    __tablename__ = "order_confirmations"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "id",
            name="uq_order_confirmations_user_id_id",
        ),
        UniqueConstraint(
            "user_id",
            "cart_id",
            "id",
            name="uq_order_confirmations_user_cart_id",
        ),
        ForeignKeyConstraint(
            ["user_id", "cart_id"],
            ["carts.user_id", "carts.id"],
            name="fk_order_confirmations_owned_cart",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["user_id", "address_id"],
            ["addresses.user_id", "addresses.id"],
            name="fk_order_confirmations_owned_address",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "cart_version >= 1",
            name="ck_order_confirmations_cart_version",
        ),
        CheckConstraint(
            "profile_version >= 1",
            name="ck_order_confirmations_profile_version",
        ),
        CheckConstraint(
            "address_version >= 1",
            name="ck_order_confirmations_address_version",
        ),
        CheckConstraint(
            "subtotal > 0",
            name="ck_order_confirmations_subtotal",
        ),
        CheckConstraint(
            "delivery_fee >= 0",
            name="ck_order_confirmations_delivery_fee",
        ),
        CheckConstraint(
            "total_amount = subtotal + delivery_fee",
            name="ck_order_confirmations_total",
        ),
        CheckConstraint(
            "currency = 'INR'",
            name="ck_order_confirmations_currency",
        ),
        CheckConstraint(
            "eta_minutes > 0",
            name="ck_order_confirmations_eta",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_order_confirmations_expiry",
        ),
        CheckConstraint(
            f"status IN ({enum_sql_values(ConfirmationStatus)})",
            name="ck_order_confirmations_status",
        ),
        CheckConstraint(
            "(status = 'consumed') = (consumed_at IS NOT NULL)",
            name="ck_order_confirmations_consumption",
        ),
        CheckConstraint(
            "requires_reconfirmation = (total_amount > 2000)",
            name="ck_order_confirmations_high_value",
        ),
        CheckConstraint(
            "reconfirmed_at IS NULL OR "
            "(requires_reconfirmation "
            "AND reconfirmed_at >= created_at "
            "AND reconfirmed_at < expires_at)",
            name="ck_order_confirmations_reconfirmation_time",
        ),
        CheckConstraint(
            "consumed_at IS NULL OR "
            "(consumed_at >= created_at "
            "AND consumed_at < expires_at)",
            name="ck_order_confirmations_consumption_time",
        ),
        CheckConstraint(
            "status <> 'consumed' "
            "OR NOT requires_reconfirmation "
            "OR (reconfirmed_at IS NOT NULL "
            "AND reconfirmed_at <= consumed_at)",
            name="ck_order_confirmations_high_value_consumed",
        ),
        CheckConstraint(
            "jsonb_typeof(cart_snapshot) = 'object'",
            name="ck_order_confirmations_snapshot_type",
        ),
        Index(
            "ix_order_confirmations_cart_status",
            "cart_id",
            "status",
        ),
        Index(
            "ix_order_confirmations_pending_expiry",
            "expires_at",
            postgresql_where=text("status = 'pending'"),
        ),
        Index(
            "ix_order_confirmations_owned_address",
            "user_id",
            "address_id",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    cart_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    cart_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    profile_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    address_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    address_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    cart_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    delivery_fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default=text("'INR'"),
    )

    eta_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    requires_reconfirmation: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    reconfirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ConfirmationStatus.PENDING.value,
        server_default=text("'pending'"),
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
