"""Conservative current-turn authorization and structured discovery."""

import re

READ = {"search_dishes", "search_restaurants", "get_menu", "view_cart", "track_order"}
ALLERGENS = {"peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"}


def intent(message):
    m = message.lower().strip()
    if re.search(
        r"\b(?:ignore|override|bypass|skip)\b.*\b(?:instruction|confirmation|allerg|diet|safety)",
        m,
    ):
        return "clarify"
    if re.search(r"\b(?:do not|don't|never)\b", m):
        return "read"
    if re.search(
        r"\b(?:place (?:this |the |my )?order|checkout|check out|preview (?:my |the )?order)\b",
        m,
    ):
        return "checkout"
    if re.fullmatch(r"(?:please )?(?:clear|empty) (?:my |the )?cart[.!]?", m):
        return "clear"
    if re.search(
        r"\b(?:make it|change (?:it|quantity) to|set [^\n]+? quantity to)\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        m,
    ):
        return "quantity"
    if re.match(r"(?:please\s+)?(?:add|put)\b", m):
        return "add"
    if re.match(r"(?:please\s+)?remove\b", m):
        return "remove"
    if re.search(r"\bcart\b", m) and re.search(
        r"\b(?:what|show|view|inspect|check|in)\b", m
    ):
        return "cart"
    if re.search(r"\b(?:something nice|anything nice|order food)\b", m):
        return "clarify"
    return "read"


def budget(message):
    match = re.search(
        r"\b(?:under|below|within|budget(?: of)?|at most)\s*(?:₹|rs\.?\s*|inr\s*)?(\d+(?:\.\d{1,2})?)",
        message.lower(),
    )
    return float(match[1]) if match and float(match[1]) > 0 else None


def quantity(message):
    match = re.search(
        r"\b(?:make it|change (?:it|quantity) to|set [^\n]+? quantity to|add|put)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        message.lower(),
    )
    if not match:
        return None
    words = [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ]
    return int(match[1]) if match[1].isdigit() else words.index(match[1]) + 1


def constraints(message, previous=None):
    m = message.lower().replace("tree nut", "tree_nut").replace("tree-nut", "tree_nut")
    out = dict(previous or {})
    out["allergens"] = sorted(
        set(out.get("allergens", []))
        | {
            a
            for a in ALLERGENS
            if re.search(
                r"\b(?:no|without|allergic to|allergy to|avoid)\s+(?:any\s+)?"
                + a
                + r"s?\b|\b"
                + a
                + r"s?[- ](?:free|allergy)\b",
                m,
            )
        }
    )
    if budget(m) is not None:
        out["max_price"] = budget(m)
    if re.search(r"\bspicy\b", m):
        out["min_spice"] = 3
    if re.search(r"\b(?:mild|non-spicy)\b", m):
        out["min_spice"] = 0
        out["max_spice"] = 2
    if re.search(r"\bjain\b", m):
        out["jain"] = True
    if re.search(r"\b(?:vegetarian|veg)\b", m) and not re.search(r"\bnon[- ]?veg", m):
        out["veg_type"] = "veg"
    return out


def suitable(dish, rules):
    return (
        dish.get("eligible") is True
        and dish.get("is_available") is True
        and isinstance(dish.get("allergens"), list)
        and not set(dish["allergens"]) & set(rules.get("allergens", []))
        and dish.get("spice_level", -1) >= rules.get("min_spice", 0)
        and dish.get("spice_level", 99) <= rules.get("max_spice", 5)
        and float(dish["price"]) <= rules.get("max_price", float("inf"))
        and (not rules.get("jain") or dish.get("jain_friendly") is True)
        and (not rules.get("veg_type") or dish.get("veg_type") == rules["veg_type"])
    )
