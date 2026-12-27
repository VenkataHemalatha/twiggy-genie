"""SQLAlchemy model registration for Twiggy Genie."""

from app.models.address import Address
from app.models.allergen import (
    Allergen,
    DishAllergen,
    UserAllergen,
)
from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.models.order import Order, OrderItem
from app.models.order_confirmation import OrderConfirmation
from app.models.order_event import OrderEvent
from app.models.restaurant import Restaurant
from app.models.user import User
from app.models.user_profile import UserProfile

__all__ = [
    "Address",
    "Allergen",
    "Cart",
    "CartItem",
    "Dish",
    "DishAllergen",
    "Order",
    "OrderConfirmation",
    "OrderEvent",
    "OrderItem",
    "Restaurant",
    "User",
    "UserAllergen",
    "UserProfile",
]
