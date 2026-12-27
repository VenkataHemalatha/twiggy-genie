from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Quantity(Input):
    quantity: int = Field(ge=1, le=100, strict=True)


class AddItem(Quantity):
    dish_id: str = Field(pattern=r"^D\d{4}$")


class CartSettings(Input):
    address_id: UUID | None = None
    budget_limit: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )


class Approval(Input):
    confirmation_id: UUID
    approved: bool = Field(strict=True)


class Cancellation(Input):
    reason: str = Field(default="Cancelled by user", max_length=500)
