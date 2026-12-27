"""Restaurant menu item model."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import VegType, enum_sql_values
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.allergen import DishAllergen
    from app.models.restaurant import Restaurant


class Dish(TimestampMixin, Base):
    """Menu item imported from the Twiggy dataset."""

    __tablename__ = "dishes"

    __table_args__ = (
        UniqueConstraint(
            "restaurant_id",
            "id",
            name="uq_dishes_restaurant_id_id",
        ),
        CheckConstraint(
            "id ~ '^D[0-9]{4}$'",
            name="ck_dishes_id_format",
        ),
        CheckConstraint(
            f"veg_type IN ({enum_sql_values(VegType)})",
            name="ck_dishes_veg_type",
        ),
        CheckConstraint(
            "NOT jain_friendly OR veg_type = 'veg'",
            name="ck_dishes_jain_compatibility",
        ),
        CheckConstraint(
            "spice_level BETWEEN 0 AND 5",
            name="ck_dishes_spice_level",
        ),
        CheckConstraint(
            "price > 0",
            name="ck_dishes_price",
        ),
        CheckConstraint(
            "prep_minutes > 0",
            name="ck_dishes_prep_minutes",
        ),
        CheckConstraint(
            "rating BETWEEN 0 AND 5",
            name="ck_dishes_rating",
        ),
        Index(
            "ix_dishes_restaurant_veg_type",
            "restaurant_id",
            "veg_type",
        ),
        Index(
            "ix_dishes_restaurant_price",
            "restaurant_id",
            "price",
        ),
        Index(
            "ix_dishes_restaurant_jain",
            "restaurant_id",
            "jain_friendly",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(5),
        primary_key=True,
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(4),
        ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(200),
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

    spice_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    prep_minutes: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    rating: Mapped[Decimal] = mapped_column(
        Numeric(2, 1),
        nullable=False,
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    restaurant: Mapped["Restaurant"] = relationship(
        back_populates="dishes",
    )

    allergen_links: Mapped[list["DishAllergen"]] = relationship(
        back_populates="dish",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
