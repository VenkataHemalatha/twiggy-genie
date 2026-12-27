from types import SimpleNamespace

import pytest

from app.agent.engine import Conversation, run_turn
from app.agent.policy import intent, quantity


@pytest.mark.parametrize(
    "message,kind,count",
    [
        ("Add one D0009 to my cart.", "add", 1),
        ("Set D0009 quantity to 2.", "quantity", 2),
        ("Remove D0009 from my cart.", "remove", None),
    ],
)
def test_button_commands(message, kind, count):
    assert intent(message) == kind
    assert quantity(message) == count


@pytest.mark.asyncio
async def test_exact_dish_id():
    dish = {
        "id": "D0009",
        "name": "Rava Upma",
        "restaurant_id": "R001",
        "eligible": True,
        "is_available": True,
        "allergens": [],
        "spice_level": 2,
        "price": 228,
        "veg_type": "veg",
        "jain_friendly": True,
    }
    calls = []

    class Session:
        async def call_tool(self, name, args):
            calls.append((name, args))
            return SimpleNamespace(
                isError=False, structuredContent={"items": [], "restaurant_id": None}
            )

    state = Conversation("user", candidates=[dish])
    events = [
        event
        async for event in run_turn(
            state, Session(), None, {}, "Add one D0009 to my cart."
        )
    ]
    assert ("add_to_cart", {"dish_id": "D0009", "quantity": 1}) in calls
    assert events[-1]["type"] == "text"
