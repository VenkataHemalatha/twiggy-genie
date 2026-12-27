"""Offline agent policy tests; no paid provider calls."""

from types import SimpleNamespace

import pytest

from app.agent.engine import Conversation, Store, compact, definitions, run_turn
from app.agent.routes import Turn


class FakeSession:
    def __init__(self, high=False):
        self.calls = []
        self.high = high

    async def list_tools(self):
        return SimpleNamespace(
            tools=[
                SimpleNamespace(name=n, description=n, inputSchema={"type": "object"})
                for n in ("preview_order", "place_order", "confirm_high_value_order")
            ]
        )

    async def call_tool(self, name, args):
        self.calls.append((name, args))
        data = (
            {
                "id": "preview",
                "requires_reconfirmation": self.high,
                "total_amount": 2100 if self.high else 200,
                "eta_minutes": 30,
                "cart_snapshot": {"items": [], "default_budget": 500},
            }
            if name == "preview_order"
            else {"id": "order"}
        )
        return SimpleNamespace(isError=False, structuredContent=data)


class FakeProvider:
    def __init__(self, name):
        self.name = name
        self.count = 0

    async def complete(self, history, tools):
        self.count += 1
        if self.count > 1:
            return {"content": "Done"}
        return {
            "tool_calls": [
                {"id": "call1", "function": {"name": self.name, "arguments": "{}"}}
            ]
        }


async def collect(state, session, provider, **kwargs):
    return [
        e
        async for e in run_turn(
            state,
            session,
            provider,
            {},
            kwargs.pop("message", "preview my order"),
            **kwargs,
        )
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("high", [False, True])
async def test_checkout(high):
    state = Conversation("a")
    session = FakeSession(high)
    provider = FakeProvider("preview_order")
    events = await collect(state, session, provider)
    assert events[-1]["type"] == "approval"
    assert [n for n, _ in session.calls] == ["preview_order"]
    await collect(
        state,
        session,
        provider,
        action="approve",
        confirmation_id="wrong",
        approval_stage=1,
    )
    assert len(session.calls) == 1
    await collect(
        state,
        session,
        provider,
        action="approve",
        confirmation_id="preview",
        approval_stage=1,
    )
    if high:
        assert len(session.calls) == 1
        await collect(
            state,
            session,
            provider,
            action="approve",
            confirmation_id="preview",
            approval_stage=1,
        )
        assert len(session.calls) == 1
        await collect(
            state,
            session,
            provider,
            action="approve",
            confirmation_id="preview",
            approval_stage=2,
        )
        assert session.calls[-2][0] == "confirm_high_value_order"
    assert session.calls[-1][0] == "place_order"
    assert state.pending is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name", ["place_order", "confirm_high_value_order", "cancel_order"]
)
async def test_model_cannot_authorize(name):
    session = FakeSession()
    await collect(Conversation("a"), session, FakeProvider(name), message="find food")
    assert session.calls == []


def test_store_isolation():
    store = Store()
    key = store.create("a")
    with pytest.raises(KeyError):
        store.get(key, "b")
    assert store.get(key, "a").owner == "a"


def test_redaction():
    assert compact(
        {"address": {"secret": "x"}, "user_id": "a", "items": [{"id": "d"}]}
    ) == {"items": [{"id": "d"}]}


def test_tool_schema_exclusion():
    assert definitions([SimpleNamespace(name="place_order")]) == []


def test_approval_requires_stage():
    with pytest.raises(ValueError):
        Turn(action="approve", confirmation_id="4b6dd75b-d0ff-45b9-8a66-5cb72716a1f9")


@pytest.mark.asyncio
async def test_cart_read_only():
    session = FakeSession()
    await collect(
        Conversation("a"),
        session,
        FakeProvider("add_to_cart"),
        message="What is currently in my cart?",
    )
    assert session.calls == [("view_cart", {})]


def test_structured_constraints():
    from app.agent.policy import constraints, suitable

    rules = constraints(
        "Find spicy vegetarian food under 300. I am allergic to peanuts."
    )
    dish = {
        "eligible": True,
        "is_available": True,
        "allergens": [],
        "spice_level": 3,
        "price": 92,
        "veg_type": "veg",
    }
    assert suitable(dish, rules)
    assert not suitable(dict(dish, allergens=["peanut"]), rules)
    assert not suitable(dict(dish, spice_level=0), rules)
    assert not suitable(dict(dish, price=301), rules)
