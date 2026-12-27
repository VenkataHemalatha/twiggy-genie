"""Restaurant catalogue model."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import City, enum_sql_values
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.dish import Dish


class Restaurant(TimestampMixin, Base):
    """Restaurant imported from the Twiggy dataset."""

    __tablename__ = "restaurants"

    __table_args__ = (
        CheckConstraint(
            "id ~ '^R[0-9]{3}$'",
            name="ck_restaurants_id_format",
        ),
        CheckConstraint(
            f"city IN ({enum_sql_values(City)})",
            name="ck_restaurants_city",
        ),
        CheckConstraint(
            "rating BETWEEN 0 AND 5",
            name="ck_restaurants_rating",
        ),
        CheckConstraint(
            "price_band BETWEEN 1 AND 4",
            name="ck_restaurants_price_band",
        ),
        CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="ck_restaurants_latitude",
        ),
        CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="ck_restaurants_longitude",
        ),
        Index(
            "ix_restaurants_city_open",
            "city",
            "is_open",
        ),
        Index(
            "ix_restaurants_city_cuisine_open",
            "city",
            "cuisine",
            "is_open",
        ),
        Index(
            "ix_restaurants_city_rating",
            "city",
            "rating",
        ),
        Index(
            "ix_restaurants_city_price_band",
            "city",
            "price_band",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(4),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    city: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    cuisine: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    latitude: Mapped[Decimal] = mapped_column(
        Numeric(9, 6),
        nullable=False,
    )

    longitude: Mapped[Decimal] = mapped_column(
        Numeric(9, 6),
        nullable=False,
    )

    rating: Mapped[Decimal] = mapped_column(
        Numeric(2, 1),
        nullable=False,
    )

    open_hours: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    price_band: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    dishes: Mapped[list["Dish"]] = relationship(
        back_populates="restaurant",
        passive_deletes="all",
    )
