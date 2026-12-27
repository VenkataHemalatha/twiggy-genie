"""Real SDK client against a running Twiggy backend; creates simulated orders."""

import asyncio
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE = os.getenv("TWIGGY_URL", "http://127.0.0.1:8000").rstrip("/")


async def main():
    async with httpx.AsyncClient() as http:

        async def token():
            r = await http.post(
                BASE + "/api/eval/token",
                json={
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "city": "Bengaluru",
                    "budget": 500,
                },
            )
            r.raise_for_status()
            return r.json()["token"]

        a, b = (await token(), await token())
        r = await http.post(
            BASE + "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert r.status_code == 401
    async with (
        streamablehttp_client(
            BASE + "/mcp", headers={"Authorization": "Bearer " + a}
        ) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        tools = await session.list_tools()
        names = {t.name for t in tools.tools}
        assert {
            "search_restaurants",
            "get_menu",
            "add_to_cart",
            "view_cart",
            "preview_order",
            "place_order",
            "track_order",
            "cancel_order",
        } <= names
        assert all(t.outputSchema for t in tools.tools)

        async def call(name, args=None, error=False):
            r = await session.call_tool(name, args or {})
            assert bool(r.isError) == error, (name, r.content)
            print(name, "expected rejection" if error else "PASS")
            return r.structuredContent

        restaurants = (await call("search_restaurants"))["result"]
        dishes = (await call("get_menu", {"restaurant_id": restaurants[0]["id"]}))[
            "result"
        ]
        dish = next(d for d in dishes if float(d["price"]) <= 500)
        await call("add_to_cart", {"dish_id": dish["id"], "quantity": 1})
        await call("view_cart")
        preview = await call("preview_order")
        args = {"confirmation_id": preview["id"], "approved": False}
        await call("place_order", args, error=True)
        args["approved"] = True
        order = await call("place_order", args)
        replay = await call("place_order", args)
        assert replay["id"] == order["id"]
        await call("track_order", {"order_id": order["id"]})
        async with (
            streamablehttp_client(
                BASE + "/mcp", headers={"Authorization": "Bearer " + b}
            ) as (r2, w2, _),
            ClientSession(r2, w2) as other,
        ):
            await other.initialize()
            denied = await other.call_tool("track_order", {"order_id": order["id"]})
            assert denied.isError
            cart = await other.call_tool("view_cart", {})
            assert not cart.isError and (not cart.structuredContent["items"])
        await call("cancel_order", {"order_id": order["id"]})
    print("REAL MCP CLIENT SMOKE PASSED")


if __name__ == "__main__":
    asyncio.run(main())
