"""Typed REST responses. Numeric JSON representation remains Phase 4 compatible."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, PlainSerializer

from app.schemas.address import AddressResponse

Number = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
Status = Literal[
    "PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"
]
Veg = Literal["veg", "egg", "nonveg"]


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    latitude: Number
    longitude: Number
    rating: Number
    open_hours: str
    is_open: bool
    price_band: int
    created_at: datetime
    updated_at: datetime
    eta_minutes: int | None = None


class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: Veg
    jain_friendly: bool
    spice_level: int
    price: Number
    prep_minutes: int
    rating: Number
    is_available: bool
    created_at: datetime
    updated_at: datetime
    allergens: list[str]
    eligible: bool


class CartItemResponse(BaseModel):
    id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Number
    line_total: Number
    veg_type: Veg
    jain_friendly: bool
    allergen_snapshot: list[str]
    prep_minutes: int
    eligible: bool


class CartResponse(BaseModel):
    id: UUID | None
    restaurant_id: str | None
    items: list[CartItemResponse]
    total_amount: Number
    subtotal: Number
    delivery_fee: Number
    currency: Literal["INR"]
    budget_limit: Number | None
    default_budget: Number
    address: AddressResponse | None
    eta_minutes: int | None


class PreviewResponse(BaseModel):
    id: UUID
    user_id: UUID
    cart_id: UUID
    cart_version: int
    profile_version: int
    address_id: UUID
    address_version: int
    cart_snapshot: CartResponse
    subtotal: Number
    delivery_fee: Number
    total_amount: Number
    currency: Literal["INR"]
    eta_minutes: int
    requires_reconfirmation: bool
    reconfirmed_at: datetime | None
    status: Literal["pending", "consumed", "expired", "invalidated"]
    expires_at: datetime
    consumed_at: datetime | None
    created_at: datetime


class ConfirmResponse(BaseModel):
    confirmed: bool


class PreferenceSnapshot(BaseModel):
    user_id: UUID
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    city: str
    default_budget: Number
    version: int
    created_at: datetime
    updated_at: datetime
    allergens: list[str]


class OrderSummary(BaseModel):
    id: UUID
    user_id: UUID
    restaurant_id: str
    restaurant_name: str
    cart_id: UUID
    confirmation_id: UUID
    status: Status
    subtotal: Number
    delivery_fee: Number
    total_amount: Number
    currency: Literal["INR"]
    delivery_address_snapshot: AddressResponse
    preference_snapshot: PreferenceSnapshot
    eta_minutes: int
    placed_at: datetime
    estimated_delivery_at: datetime
    delivered_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    next_transition_at: datetime | None
    updated_at: datetime


class OrderItemResponse(BaseModel):
    id: UUID
    order_id: UUID
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Number
    line_total: Number
    veg_type: Veg
    jain_friendly: bool
    allergen_snapshot: list[str]
    prep_minutes: int
    created_at: datetime


class EventResponse(BaseModel):
    id: int
    order_id: UUID
    sequence_no: int
    previous_status: Status | None
    status: Status
    message: str
    source: Literal["user", "simulator", "system"]
    created_at: datetime


class OrderResponse(OrderSummary):
    items: list[OrderItemResponse]
    events: list[EventResponse]
