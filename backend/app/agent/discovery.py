"""Read-only catalogue discovery for explicit cuisine, category and ETA constraints."""

import re
from math import asin, ceil, cos, radians, sin, sqrt

from app.agent.policy import suitable

CUISINES = (
    "South Indian",
    "North Indian",
    "Chinese",
    "Street Food",
    "Healthy",
    "Seafood",
    "Biryani",
    "Desserts",
)


def discovery_plan(message):
    m = message.lower()
    eta = re.search(r"(?:within|in|under)\s+(\d+)\s*(?:minutes?|mins?)\b", m)
    cuisine = next(
        (c for c in CUISINES if re.search(r"\b" + re.escape(c.lower()) + r"\b", m)),
        None,
    )
    if re.search(r"\bdesserts?\b", m):
        cuisine = "Desserts"
    dish = re.search(r"\b(paneer|chicken|veg dum|mutton|egg)\s+biryanis?\b", m)
    return cuisine, dish[1] + " biryani" if dish else "", int(eta[1]) if eta else None


def delivery_eta(restaurant, address, dish):
    if not address or address.get("city") != restaurant.get("city"):
        return None
    try:
        x, y = (
            radians(float(restaurant["latitude"])),
            radians(float(address["latitude"])),
        )
        z = radians(float(address["longitude"]) - float(restaurant["longitude"]))
        h = sin((y - x) / 2) ** 2 + cos(x) * cos(y) * sin(z / 2) ** 2
        return int(dish["prep_minutes"]) + ceil(
            6371 * 2 * asin(sqrt(min(1, max(0, h)))) * 3
        )
    except (KeyError, ValueError, TypeError):
        return None


async def discover(state, session, message, call, compact):
    cuisine, query, max_eta = discovery_plan(message)
    rules = state.rules
    address = None
    if max_eta is not None:
        yield {"type": "tool_start", "name": "view_cart", "arguments": {}}
        ok, cart = await call(session, "view_cart", {})
        yield {
            "type": "tool_result",
            "name": "view_cart",
            "ok": ok,
            "result": compact(cart),
        }
        address = cart.get("address") if ok else None
    args = {"open_only": True}
    if cuisine:
        args["cuisine"] = cuisine
    if max_eta is not None:
        args["max_eta"] = max_eta
    if "max_price" in rules:
        args["max_price"] = rules["max_price"]
    yield {"type": "tool_start", "name": "search_restaurants", "arguments": args}
    ok, result = await call(session, "search_restaurants", args)
    restaurants = result.get("result", []) if ok else []
    yield {
        "type": "tool_result",
        "name": "search_restaurants",
        "ok": ok,
        "result": compact(result),
    }
    matches = []
    # Dataset has at most 20 restaurants per city. Bound the fan-out.
    for restaurant in restaurants[:20]:
        args = {"restaurant_id": restaurant["id"], "q": query}
        if "max_price" in rules:
            args["max_price"] = rules["max_price"]
        if rules.get("jain") or rules.get("veg_type") == "veg":
            args["veg_type"] = "veg"
        yield {"type": "tool_start", "name": "get_menu", "arguments": args}
        ok, result = await call(session, "get_menu", args)
        selected = []
        for dish in result.get("result", []) if ok else []:
            if not suitable(dish, rules):
                continue
            eta = delivery_eta(restaurant, address, dish)
            if max_eta is not None and (eta is None or eta > max_eta):
                continue
            selected.append(
                {**dish, "cuisine": restaurant.get("cuisine"), "eta_minutes": eta}
            )
        matches.extend(selected)
        yield {
            "type": "tool_result",
            "name": "get_menu",
            "ok": ok,
            "result": compact({"result": selected}),
        }
    state.candidates = sorted(matches, key=lambda d: (float(d["price"]), d["id"]))[:8]
    if not state.candidates:
        text = "No matching dishes satisfy these constraints. Would you like a different dish or cuisine?"
    else:
        text = "\n".join(
            f"{d['name']} ({d['id']}): INR {d['price']}"
            + (
                f", estimated delivery {d['eta_minutes']} minutes"
                if d["eta_minutes"] is not None
                else ""
            )
            for d in state.candidates[:5]
        )
        text += "\nWhich dish and quantity would you like to add? Catalogue allergen data cannot guarantee absence of cross-contamination."
    yield {"type": "text", "text": text}
