"""Persistent order status transition history."""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import (
    OrderEventSource,
    OrderStatus,
    enum_sql_values,
)
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.order import Order


class OrderEvent(CreatedAtMixin, Base):
    """An individual event in an order's lifecycle."""

    __tablename__ = "order_events"

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "sequence_no",
            name="uq_order_events_order_sequence",
        ),
        CheckConstraint(
            "sequence_no >= 1",
            name="ck_order_events_sequence",
        ),
        CheckConstraint(
            f"source IN ({enum_sql_values(OrderEventSource)})",
            name="ck_order_events_source",
        ),
        CheckConstraint(
            f"status IN ({enum_sql_values(OrderStatus)})",
            name="ck_order_events_status",
        ),
        CheckConstraint(
            "previous_status IS NULL OR "
            f"previous_status IN ({enum_sql_values(OrderStatus)})",
            name="ck_order_events_previous_status",
        ),
        CheckConstraint(
            "(sequence_no = 1 "
            "AND previous_status IS NULL "
            "AND status = 'PLACED') "
            "OR "
            "(sequence_no > 1 "
            "AND previous_status IS NOT NULL "
            "AND status <> 'PLACED')",
            name="ck_order_events_initial_event",
        ),
        CheckConstraint(
            "previous_status IS NULL OR previous_status <> status",
            name="ck_order_events_status_changed",
        ),
        CheckConstraint(
            "previous_status IS NULL "
            "OR (previous_status = 'PLACED' "
            "AND status IN ('ACCEPTED', 'CANCELLED')) "
            "OR (previous_status = 'ACCEPTED' "
            "AND status IN ('PREPARING', 'CANCELLED')) "
            "OR (previous_status = 'PREPARING' "
            "AND status = 'OUT_FOR_DELIVERY') "
            "OR (previous_status = 'OUT_FOR_DELIVERY' "
            "AND status = 'DELIVERED')",
            name="ck_order_events_allowed_transition",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )

    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
    )

    sequence_no: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    previous_status: Mapped[str | None] = mapped_column(
        String(25),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(25),
        nullable=False,
    )

    message: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    order: Mapped["Order"] = relationship(
        back_populates="events",
    )
