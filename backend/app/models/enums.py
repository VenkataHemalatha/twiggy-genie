"""Shared domain enumerations for Twiggy Genie."""

from enum import StrEnum


class DietType(StrEnum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"


class VegType(StrEnum):
    VEG = "veg"
    EGG = "egg"
    NONVEG = "nonveg"


class City(StrEnum):
    BENGALURU = "Bengaluru"
    MUMBAI = "Mumbai"
    DELHI = "Delhi"
    HYDERABAD = "Hyderabad"
    CHENNAI = "Chennai"
    PUNE = "Pune"


class AllergenCode(StrEnum):
    PEANUT = "peanut"
    TREE_NUT = "tree_nut"
    DAIRY = "dairy"
    GLUTEN = "gluten"
    SOY = "soy"
    EGG = "egg"
    SHELLFISH = "shellfish"


class CartStatus(StrEnum):
    ACTIVE = "active"
    CONVERTED = "converted"
    ABANDONED = "abandoned"


class ConfirmationStatus(StrEnum):
    PENDING = "pending"
    CONSUMED = "consumed"
    EXPIRED = "expired"
    INVALIDATED = "invalidated"


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class OrderEventSource(StrEnum):
    USER = "user"
    SIMULATOR = "simulator"
    SYSTEM = "system"


TERMINAL_ORDER_STATUSES = frozenset(
    {
        OrderStatus.DELIVERED,
        OrderStatus.CANCELLED,
    }
)


CANCELLABLE_ORDER_STATUSES = frozenset(
    {
        OrderStatus.PLACED,
        OrderStatus.ACCEPTED,
    }
)


ALLOWED_ORDER_TRANSITIONS = {
    OrderStatus.PLACED: frozenset(
        {
            OrderStatus.ACCEPTED,
            OrderStatus.CANCELLED,
        }
    ),
    OrderStatus.ACCEPTED: frozenset(
        {
            OrderStatus.PREPARING,
            OrderStatus.CANCELLED,
        }
    ),
    OrderStatus.PREPARING: frozenset({OrderStatus.OUT_FOR_DELIVERY}),
    OrderStatus.OUT_FOR_DELIVERY: frozenset({OrderStatus.DELIVERED}),
    OrderStatus.DELIVERED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}


def enum_sql_values(enum_class: type[StrEnum]) -> str:
    """Return SQL literals for trusted internal enum definitions."""
    return ", ".join(
        "'" + member.value.replace("'", "''") + "'" for member in enum_class
    )
