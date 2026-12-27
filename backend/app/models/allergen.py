"""Allergen catalogue and relational associations."""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import AllergenCode, enum_sql_values
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.dish import Dish
    from app.models.user import User


class Allergen(Base):
    """Standardized allergen catalogue."""

    __tablename__ = "allergens"

    __table_args__ = (
        CheckConstraint(
            f"code IN ({enum_sql_values(AllergenCode)})",
            name="ck_allergens_code",
        ),
    )

    id: Mapped[int] = mapped_column(
        SmallInteger,
        Identity(),
        primary_key=True,
    )

    code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        unique=True,
    )

    display_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )


class UserAllergen(CreatedAtMixin, Base):
    """Association between a user and a restricted allergen."""

    __tablename__ = "user_allergens"

    __table_args__ = (
        Index(
            "ix_user_allergens_allergen_id",
            "allergen_id",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    allergen_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("allergens.id", ondelete="RESTRICT"),
        primary_key=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="allergen_links",
    )

    allergen: Mapped["Allergen"] = relationship()


class DishAllergen(Base):
    """Association between a dish and a declared allergen."""

    __tablename__ = "dish_allergens"

    __table_args__ = (
        Index(
            "ix_dish_allergens_allergen_dish",
            "allergen_id",
            "dish_id",
        ),
    )

    dish_id: Mapped[str] = mapped_column(
        String(5),
        ForeignKey("dishes.id", ondelete="CASCADE"),
        primary_key=True,
    )

    allergen_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("allergens.id", ondelete="RESTRICT"),
        primary_key=True,
    )

    dish: Mapped["Dish"] = relationship(
        back_populates="allergen_links",
    )

    allergen: Mapped["Allergen"] = relationship()
