"""Delivery address schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import City


class AddressCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    label: str = Field(min_length=1, max_length=50)
    recipient_name: str = Field(min_length=1, max_length=150)

    address_line1: str = Field(min_length=1, max_length=255)
    address_line2: str | None = Field(default=None, max_length=255)
    landmark: str | None = Field(default=None, max_length=150)
    postal_code: str | None = Field(default=None, max_length=10)

    city: City

    latitude: Decimal = Field(
        ge=-90,
        le=90,
        max_digits=9,
        decimal_places=6,
    )

    longitude: Decimal = Field(
        ge=-180,
        le=180,
        max_digits=9,
        decimal_places=6,
    )

    is_default: bool = False


class AddressUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    label: str | None = Field(default=None, min_length=1, max_length=50)
    recipient_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    address_line1: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    address_line2: str | None = Field(default=None, max_length=255)
    landmark: str | None = Field(default=None, max_length=150)
    postal_code: str | None = Field(default=None, max_length=10)

    city: City | None = None

    latitude: Decimal | None = Field(
        default=None,
        ge=-90,
        le=90,
        max_digits=9,
        decimal_places=6,
    )

    longitude: Decimal | None = Field(
        default=None,
        ge=-180,
        le=180,
        max_digits=9,
        decimal_places=6,
    )

    @field_validator(
        "label",
        "recipient_name",
        "address_line1",
        "city",
        "latitude",
        "longitude",
    )
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be null.")

        return value


class AddressResponse(AddressCreate):
    id: UUID
    user_id: UUID
    is_active: bool
    version: int
    created_at: datetime
    updated_at: datetime
