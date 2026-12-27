"""Deterministic safety decisions; never interpret catalogue text as instructions."""

import logging
from enum import StrEnum

from fastapi import HTTPException

logger = logging.getLogger(__name__)
ALLERGENS = frozenset(
    {"peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"}
)


class Code(StrEnum):
    DIET = "DIET_RESTRICTED"
    ALLERGEN = "ALLERGEN_RESTRICTED"
    UNKNOWN = "UNKNOWN_SAFETY_DATA"
    UNAVAILABLE = "UNAVAILABLE"
    BUDGET = "BUDGET_EXCEEDED"
    CONFIRMATION = "CONFIRMATION_REQUIRED_OR_INVALID"
    NOT_FOUND = "RESOURCE_NOT_FOUND"
    CONFLICT = "COMMERCE_CONFLICT"


def violation(diet, veg, jain, restricted, declared):
    if (
        diet not in {"veg", "jain", "eggetarian", "nonveg"}
        or veg not in {"veg", "egg", "nonveg"}
        or not isinstance(jain, bool)
    ):
        return Code.UNKNOWN
    if not isinstance(restricted, (list, tuple, set, frozenset)) or not isinstance(
        declared, (list, tuple, set, frozenset)
    ):
        return Code.UNKNOWN
    if any(
        not isinstance(x, str) or x not in ALLERGENS for x in [*restricted, *declared]
    ):
        return Code.UNKNOWN
    if (
        (diet == "veg" and veg != "veg")
        or (diet == "jain" and (veg != "veg" or not jain))
        or (diet == "eggetarian" and veg == "nonveg")
    ):
        return Code.DIET
    if set(restricted) & set(declared):
        return Code.ALLERGEN
    return None


def compatible(diet, veg, jain, restricted, declared):
    return violation(diet, veg, jain, restricted, declared) is None


def reject(message, status=409, code=None):
    if code is None:
        text = message.lower()
        if status == 404:
            code = Code.NOT_FOUND
        elif "budget" in text:
            code = Code.BUDGET
        elif any(
            word in text
            for word in ("confirmation", "approval", "preview changed", "cart changed")
        ):
            code = Code.CONFIRMATION
        elif "unavailable" in text or "closed" in text:
            code = Code.UNAVAILABLE
        else:
            code = Code.CONFLICT
    # Only static codes and status are logged: no tokens, addresses or user text.
    logger.warning("commerce_rejected code=%s status=%s", code.value, status)
    # Preserve the existing REST detail string and expose a stable machine code.
    raise HTTPException(
        status_code=status, detail=message, headers={"X-Safety-Code": code.value}
    )


def require_dish(profile, dish):
    code = violation(
        profile["diet"],
        dish["veg_type"],
        dish["jain_friendly"],
        profile["allergens"],
        dish["allergens"],
    )
    if code is not None:
        reject("Dish violates dietary or declared-allergen restrictions", code=code)
    if not dish["is_available"]:
        reject("Dish unavailable", code=Code.UNAVAILABLE)


RESTAURANT_FIELDS = (
    "id",
    "name",
    "city",
    "cuisine",
    "latitude",
    "longitude",
    "rating",
    "open_hours",
    "is_open",
    "price_band",
    "created_at",
    "updated_at",
    "eta_minutes",
)
DISH_FIELDS = (
    "id",
    "restaurant_id",
    "name",
    "veg_type",
    "jain_friendly",
    "spice_level",
    "price",
    "prep_minutes",
    "rating",
    "is_available",
    "created_at",
    "updated_at",
    "allergens",
    "eligible",
)


def restaurant_projection(row):
    return {key: row[key] for key in RESTAURANT_FIELDS if key in row}


def dish_projection(row):
    return {key: row[key] for key in DISH_FIELDS if key in row}
