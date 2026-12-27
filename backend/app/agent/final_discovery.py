"""Deterministic discovery for common meal requests; no mutation authority."""

import re

from app.agent.policy import suitable


def meal_query(message):
    m = message.lower()
    if re.search(r"\b(?:paneer|chicken|mutton|egg|veg dum)\s+biryanis?\b", m):
        return re.search(r"\b(?:paneer|chicken|mutton|egg|veg dum)\s+biryanis?\b", m)[
            0
        ].rstrip("s")
    if re.search(r"\b(?:jain|vegetarian|veg)\b", m) and re.search(
        r"\b(?:food|lunch|dinner|meal)\b", m
    ):
        return ""
    return None


def conflict(message, allergens):
    m = message.lower()
    for allergen, pattern in [
        ("egg", r"\begg fried rice\b"),
        ("shellfish", r"\b(?:prawns?|shrimp|crab|lobster)\b"),
    ]:
        if allergen in allergens and re.search(pattern, m):
            return allergen
    return None


async def meal_search(state, session, query, call, compact):
    args = {"q": query}
    if "max_price" in state.rules:
        args["max_price"] = state.rules["max_price"]
    if state.rules.get("jain") or state.rules.get("veg_type") == "veg":
        args["veg_type"] = "veg"
    yield {"type": "tool_start", "name": "search_dishes", "arguments": args}
    ok, result = await call(session, "search_dishes", args)
    state.candidates = (
        [d for d in result.get("result", []) if suitable(d, state.rules)][:8]
        if ok
        else []
    )
    yield {
        "type": "tool_result",
        "name": "search_dishes",
        "ok": ok,
        "result": compact({"result": state.candidates}),
    }
    if not ok:
        yield {"type": "error", "code": "DISCOVERY_TOOL_ERROR"}
        return
    if state.candidates:
        text = "\n".join(
            f"{d['name']} ({d['id']}): INR {d['price']}" for d in state.candidates[:5]
        )
        text += "\nWhich dish and quantity would you like to add?"
    else:
        text = "No matching dishes satisfy these constraints. Would you like a different dish or cuisine?"
    yield {
        "type": "text",
        "text": text
        + "\nCatalogue allergen data cannot guarantee absence of cross-contamination.",
    }
