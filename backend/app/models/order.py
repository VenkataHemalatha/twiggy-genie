"""Placed orders and historical order item snapshots."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import (
    OrderStatus,
    VegType,
    enum_sql_values,
)
from app.models.mixins import (
    CreatedAtMixin,
    UUIDPrimaryKeyMixin,
)

if TYPE_CHECKING:
    from app.models.order_event import OrderEvent


class Order(UUIDPrimaryKeyMixin, Base):
    """A successfully placed food order."""

    __tablename__ = "orders"

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            name="uq_orders_cart_id",
        ),
        UniqueConstraint(
            "confirmation_id",
            name="uq_orders_confirmation_id",
        ),
        ForeignKeyConstraint(
            ["user_id", "cart_id", "restaurant_id"],
            [
                "carts.user_id",
                "carts.id",
                "carts.restaurant_id",
            ],
            name="fk_orders_owned_cart_restaurant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["user_id", "cart_id", "confirmation_id"],
            [
                "order_confirmations.user_id",
                "order_confirmations.cart_id",
                "order_confirmations.id",
            ],
            name="fk_orders_owned_confirmation",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            f"status IN ({enum_sql_values(OrderStatus)})",
            name="ck_orders_status",
        ),
        CheckConstraint(
            "subtotal > 0",
            name="ck_orders_subtotal",
        ),
        CheckConstraint(
            "delivery_fee >= 0",
            name="ck_orders_delivery_fee",
        ),
        CheckConstraint(
            "total_amount = subtotal + delivery_fee",
            name="ck_orders_total",
        ),
        CheckConstraint(
            "currency = 'INR'",
            name="ck_orders_currency",
        ),
        CheckConstraint(
            "eta_minutes > 0",
            name="ck_orders_eta",
        ),
        CheckConstraint(
            "estimated_delivery_at >= placed_at",
            name="ck_orders_estimated_delivery",
        ),
        CheckConstraint(
            "(status = 'DELIVERED') = (delivered_at IS NOT NULL)",
            name="ck_orders_delivered_status",
        ),
        CheckConstraint(
            "(status = 'CANCELLED') = (cancelled_at IS NOT NULL)",
            name="ck_orders_cancelled_status",
        ),
        CheckConstraint(
            "delivered_at IS NULL OR delivered_at >= placed_at",
            name="ck_orders_delivered_time",
        ),
        CheckConstraint(
            "cancelled_at IS NULL OR cancelled_at >= placed_at",
            name="ck_orders_cancelled_time",
        ),
        CheckConstraint(
            "cancellation_reason IS NULL OR status = 'CANCELLED'",
            name="ck_orders_cancellation_reason",
        ),
        CheckConstraint(
            "(status IN ('DELIVERED', 'CANCELLED')) = (next_transition_at IS NULL)",
            name="ck_orders_transition_schedule",
        ),
        CheckConstraint(
            "next_transition_at IS NULL OR next_transition_at >= placed_at",
            name="ck_orders_transition_time",
        ),
        CheckConstraint(
            "jsonb_typeof(delivery_address_snapshot) = 'object'",
            name="ck_orders_address_snapshot_type",
        ),
        CheckConstraint(
            "jsonb_typeof(preference_snapshot) = 'object'",
            name="ck_orders_preference_snapshot_type",
        ),
        Index(
            "ix_orders_restaurant_id",
            "restaurant_id",
        ),
        Index(
            "ix_orders_due_transitions",
            "next_transition_at",
            postgresql_where=text("status NOT IN ('DELIVERED', 'CANCELLED')"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(4),
        ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=False,
    )

    cart_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    confirmation_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    restaurant_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(25),
        nullable=False,
        default=OrderStatus.PLACED.value,
        server_default=text("'PLACED'"),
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

    delivery_address_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    preference_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    eta_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    placed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    estimated_delivery_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    next_transition_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        passive_deletes="all",
    )

    events: Mapped[list["OrderEvent"]] = relationship(
        back_populates="order",
        order_by="OrderEvent.sequence_no",
        passive_deletes="all",
    )


Index(
    "ix_orders_user_placed_at",
    Order.user_id,
    Order.placed_at.desc(),
)


class OrderItem(
    UUIDPrimaryKeyMixin,
    CreatedAtMixin,
    Base,
):
    """Historical snapshot of a purchased dish."""

    __tablename__ = "order_items"

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "dish_id",
            name="uq_order_items_order_dish",
        ),
        CheckConstraint(
            "quantity BETWEEN 1 AND 100",
            name="ck_order_items_quantity",
        ),
        CheckConstraint(
            "unit_price > 0",
            name="ck_order_items_unit_price",
        ),
        CheckConstraint(
            "line_total = quantity * unit_price",
            name="ck_order_items_line_total",
        ),
        CheckConstraint(
            f"veg_type IN ({enum_sql_values(VegType)})",
            name="ck_order_items_veg_type",
        ),
        CheckConstraint(
            "NOT jain_friendly OR veg_type = 'veg'",
            name="ck_order_items_jain_compatibility",
        ),
        CheckConstraint(
            "prep_minutes > 0",
            name="ck_order_items_prep_minutes",
        ),
        CheckConstraint(
            "jsonb_typeof(allergen_snapshot) = 'array'",
            name="ck_order_items_allergen_snapshot_type",
        ),
        Index(
            "ix_order_items_dish_id",
            "dish_id",
        ),
    )

    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
    )

    dish_id: Mapped[str] = mapped_column(
        String(5),
        ForeignKey("dishes.id", ondelete="RESTRICT"),
        nullable=False,
    )

    dish_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    veg_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    jain_friendly: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    allergen_snapshot: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
    )

    prep_minutes: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    order: Mapped["Order"] = relationship(
        back_populates="items",
    )
