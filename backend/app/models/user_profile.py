"""Persistent user preferences."""

from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import City, DietType, enum_sql_values
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class UserProfile(TimestampMixin, Base):
    """Dietary preferences and default ordering constraints."""

    __tablename__ = "user_profiles"

    __table_args__ = (
        CheckConstraint(
            f"diet IN ({enum_sql_values(DietType)})",
            name="ck_user_profiles_diet",
        ),
        CheckConstraint(
            f"city IN ({enum_sql_values(City)})",
            name="ck_user_profiles_city",
        ),
        CheckConstraint(
            "default_budget > 0",
            name="ck_user_profiles_budget",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_user_profiles_version",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    diet: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    city: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    default_budget: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("500.00"),
        server_default=text("500.00"),
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )

    user: Mapped["User"] = relationship(
        back_populates="profile",
    )
