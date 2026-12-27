"""Shopping cart and cart item models."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import CartStatus, enum_sql_values
from app.models.mixins import (
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class Cart(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A user's restaurant-specific shopping cart."""

    __tablename__ = "carts"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "id",
            name="uq_carts_user_id_id",
        ),
        UniqueConstraint(
            "id",
            "restaurant_id",
            name="uq_carts_id_restaurant_id",
        ),
        UniqueConstraint(
            "user_id",
            "id",
            "restaurant_id",
            name="uq_carts_user_id_id_restaurant_id",
        ),
        ForeignKeyConstraint(
            ["user_id", "address_id"],
            ["addresses.user_id", "addresses.id"],
            name="fk_carts_owned_address",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            f"status IN ({enum_sql_values(CartStatus)})",
            name="ck_carts_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_carts_version",
        ),
        CheckConstraint(
            "budget_limit IS NULL OR budget_limit > 0",
            name="ck_carts_budget",
        ),
        CheckConstraint(
            "status <> 'converted' OR restaurant_id IS NOT NULL",
            name="ck_carts_converted_restaurant",
        ),
        Index(
            "uq_carts_active_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "ix_carts_restaurant_id",
            "restaurant_id",
        ),
        Index(
            "ix_carts_owned_address",
            "user_id",
            "address_id",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    restaurant_id: Mapped[str | None] = mapped_column(
        String(4),
        ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=True,
    )

    address_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=CartStatus.ACTIVE.value,
        server_default=text("'active'"),
    )

    budget_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CartItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A selected dish and its quantity."""

    __tablename__ = "cart_items"

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="uq_cart_items_cart_dish",
        ),
        ForeignKeyConstraint(
            ["cart_id", "restaurant_id"],
            ["carts.id", "carts.restaurant_id"],
            name="fk_cart_items_cart_restaurant",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["restaurant_id", "dish_id"],
            ["dishes.restaurant_id", "dishes.id"],
            name="fk_cart_items_dish_restaurant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "quantity BETWEEN 1 AND 100",
            name="ck_cart_items_quantity",
        ),
        Index(
            "ix_cart_items_restaurant_dish",
            "restaurant_id",
            "dish_id",
        ),
    )

    cart_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(4),
        nullable=False,
    )

    dish_id: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    cart: Mapped["Cart"] = relationship(
        back_populates="items",
    )
