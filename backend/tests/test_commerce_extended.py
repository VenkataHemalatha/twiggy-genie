from datetime import UTC
from uuid import uuid4

import pytest


@pytest.fixture
def commerce(request):
    reliability_tests = {
        "test_closed_restaurant_rejection",
        "test_unavailable_dish_rejection",
        "test_concurrent_order_placement",
        "test_simulator_complete_lifecycle",
        "test_concurrent_simulator_workers",
        "test_expired_confirmation",
    }

    fixture_name = (
        "committed_api_client"
        if request.node.name in reliability_tests
        else "api_client"
    )

    api_client = request.getfixturevalue(fixture_name)

    def account(diet="veg", allergens=None):
        response = api_client.post(
            "/api/eval/token",
            json={
                "diet": diet,
                "city": "Bengaluru",
                "allergens": allergens or [],
                "budget": 500,
            },
        )
        assert response.status_code < 300, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}

    headers = account()

    def request(method, path, body=None, auth=None, expected=200):
        response = api_client.request(
            method,
            f"/api{path}",
            json=body,
            headers=headers if auth is None else auth,
        )
        assert response.status_code == expected, response.text
        return response.json()

    restaurants = request("GET", "/restaurants")
    assert restaurants

    dishes = request(
        "GET",
        f"/restaurants/{restaurants[0]['id']}/menu",
    )
    assert dishes

    return request, account, restaurants, dishes


def test_empty_cart_preview(commerce):
    request, _, _, _ = commerce
    request("POST", "/orders/preview", expected=409)


def test_invalid_confirmation(commerce):
    request, _, _, _ = commerce
    request(
        "POST",
        "/orders",
        {
            "confirmation_id": str(uuid4()),
            "approved": True,
        },
        expected=404,
    )


def test_invalid_dish(commerce):
    request, _, _, _ = commerce
    request(
        "POST",
        "/cart/items",
        {"dish_id": "D9999", "quantity": 1},
        expected=404,
    )


@pytest.mark.parametrize("quantity", [0, -1, 101])
def test_invalid_quantity(commerce, quantity):
    request, _, _, dishes = commerce
    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": quantity},
        expected=422,
    )


def test_quantity_update_and_removal(commerce):
    request, _, _, dishes = commerce

    cart = request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )
    item_id = cart["items"][0]["id"]

    cart = request(
        "PATCH",
        f"/cart/items/{item_id}",
        {"quantity": 3},
    )
    assert cart["items"][0]["quantity"] == 3

    cart = request("DELETE", f"/cart/items/{item_id}")
    assert not cart["items"]
    assert float(cart["total_amount"]) == 0


def test_repeated_add(commerce):
    request, _, _, dishes = commerce

    body = {"dish_id": dishes[0]["id"], "quantity": 1}
    request("POST", "/cart/items", body)
    cart = request("POST", "/cart/items", body)

    assert len(cart["items"]) == 1
    assert cart["items"][0]["quantity"] == 2


def test_clear_cart(commerce):
    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 2},
    )

    cart = request("DELETE", "/cart")
    assert not cart["items"]
    assert float(cart["total_amount"]) == 0
    assert cart["restaurant_id"] is None


def test_budget_rejection(commerce):
    request, _, _, dishes = commerce

    request("PATCH", "/cart", {"budget_limit": 1})

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
        expected=409,
    )

    assert not request("GET", "/cart")["items"]


def test_budget_update_rollback(commerce):
    request, _, _, dishes = commerce

    cart = request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    request(
        "PATCH",
        "/cart",
        {"budget_limit": 1},
        expected=409,
    )

    updated = request("GET", "/cart")
    assert updated["budget_limit"] == cart["budget_limit"]
    assert updated["total_amount"] == cart["total_amount"]


def test_cart_isolation(commerce):
    request, account, _, dishes = commerce
    other = account()

    cart = request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    item_id = cart["items"][0]["id"]

    assert not request("GET", "/cart", auth=other)["items"]

    request(
        "PATCH",
        f"/cart/items/{item_id}",
        {"quantity": 2},
        auth=other,
        expected=404,
    )

    request(
        "DELETE",
        f"/cart/items/{item_id}",
        auth=other,
        expected=404,
    )

    assert request("GET", "/cart")["items"][0]["quantity"] == 1


def test_cross_restaurant_rejection(commerce):
    request, _, restaurants, dishes = commerce

    assert len(restaurants) >= 2

    other_dishes = request(
        "GET",
        f"/restaurants/{restaurants[1]['id']}/menu",
    )
    assert other_dishes

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    request(
        "POST",
        "/cart/items",
        {"dish_id": other_dishes[0]["id"], "quantity": 1},
        expected=409,
    )

    assert len(request("GET", "/cart")["items"]) == 1


def test_restaurant_cuisine_filter(commerce):
    request, _, restaurants, _ = commerce

    cuisine = restaurants[0]["cuisine"]

    filtered = request(
        "GET",
        f"/restaurants?cuisine={cuisine.replace(' ', '%20')}",
    )

    assert filtered
    assert all(
        restaurant["cuisine"].lower() == cuisine.lower() for restaurant in filtered
    )


def test_restaurant_rating_filter(commerce):
    request, _, _, _ = commerce

    filtered = request("GET", "/restaurants?min_rating=4")

    assert all(float(restaurant["rating"]) >= 4 for restaurant in filtered)


def test_dish_price_filter(commerce):
    request, _, _, _ = commerce

    dishes = request("GET", "/dishes?max_price=250")

    assert all(float(dish["price"]) <= 250 for dish in dishes)


def test_description_excluded(commerce):
    request, _, restaurants, _ = commerce

    assert all("description" not in restaurant for restaurant in restaurants)

    restaurant = request(
        "GET",
        f"/restaurants/{restaurants[0]['id']}",
    )
    assert "description" not in restaurant


def test_high_value_reconfirmation(commerce):
    request, _, _, dishes = commerce

    dish = dishes[0]
    quantity = int(2000 / float(dish["price"])) + 1

    cart = request(
        "POST",
        "/cart/items",
        {"dish_id": dish["id"], "quantity": quantity},
    )

    assert float(cart["total_amount"]) > 2000

    preview = request("POST", "/orders/preview")
    assert preview["requires_reconfirmation"]

    body = {
        "confirmation_id": preview["id"],
        "approved": True,
    }

    request("POST", "/orders", body, expected=409)
    request("POST", "/orders/confirm", body)

    order = request("POST", "/orders", body)
    assert order["status"] == "PLACED"

    request("POST", f"/orders/{order['id']}/cancel", {})


def test_new_preview_invalidates_previous(commerce):
    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    first = request("POST", "/orders/preview")
    second = request("POST", "/orders/preview")

    assert first["id"] != second["id"]

    request(
        "POST",
        "/orders",
        {
            "confirmation_id": first["id"],
            "approved": True,
        },
        expected=409,
    )


def test_cancel_order_isolation(commerce):
    request, account, _, dishes = commerce
    other = account()

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    preview = request("POST", "/orders/preview")

    order = request(
        "POST",
        "/orders",
        {
            "confirmation_id": preview["id"],
            "approved": True,
        },
    )

    request(
        "POST",
        f"/orders/{order['id']}/cancel",
        {},
        auth=other,
        expected=404,
    )

    cancelled = request(
        "POST",
        f"/orders/{order['id']}/cancel",
        {},
    )

    assert cancelled["status"] == "CANCELLED"


def test_order_history_isolation(commerce):
    request, account, _, dishes = commerce
    other = account()

    request(
        "POST",
        "/cart/items",
        {"dish_id": dishes[0]["id"], "quantity": 1},
    )

    preview = request("POST", "/orders/preview")

    order = request(
        "POST",
        "/orders",
        {
            "confirmation_id": preview["id"],
            "approved": True,
        },
    )

    assert any(item["id"] == order["id"] for item in request("GET", "/orders"))

    assert all(
        item["id"] != order["id"] for item in request("GET", "/orders", auth=other)
    )


@pytest.fixture
def commerce_database(monkeypatch):
    import os

    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url
    from sqlalchemy.orm import sessionmaker

    from app.services import order_simulator

    url = make_url(os.environ["TEST_DATABASE_URL"])

    assert url.database == "twiggy_genie_test"

    engine = create_engine(url, pool_pre_ping=True)
    factory = sessionmaker(bind=engine)

    monkeypatch.setattr(
        order_simulator,
        "SessionLocal",
        factory,
    )

    try:
        yield factory
    finally:
        engine.dispose()


def test_closed_restaurant_rejection(
    commerce,
    commerce_database,
):
    from sqlalchemy import update

    from app.services.commerce_service import R

    request, _, restaurants, dishes = commerce
    rid = restaurants[0]["id"]

    with commerce_database.begin() as session:
        session.execute(update(R).where(R.c.id == rid).values(is_open=False))

    try:
        request(
            "POST",
            "/cart/items",
            {
                "dish_id": dishes[0]["id"],
                "quantity": 1,
            },
            expected=409,
        )

        assert not request("GET", "/cart")["items"]

    finally:
        with commerce_database.begin() as session:
            session.execute(update(R).where(R.c.id == rid).values(is_open=True))


def test_unavailable_dish_rejection(
    commerce,
    commerce_database,
):
    from sqlalchemy import update

    from app.services.commerce_service import D

    request, _, _, dishes = commerce
    did = dishes[0]["id"]

    with commerce_database.begin() as session:
        session.execute(update(D).where(D.c.id == did).values(is_available=False))

    try:
        request(
            "POST",
            "/cart/items",
            {
                "dish_id": did,
                "quantity": 1,
            },
            expected=409,
        )

        assert not request("GET", "/cart")["items"]

    finally:
        with commerce_database.begin() as session:
            session.execute(update(D).where(D.c.id == did).values(is_available=True))


def test_concurrent_order_placement(commerce):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {
            "dish_id": dishes[0]["id"],
            "quantity": 1,
        },
    )

    preview = request("POST", "/orders/preview")

    body = {
        "confirmation_id": preview["id"],
        "approved": True,
    }

    barrier = Barrier(2)

    def place():
        barrier.wait(timeout=10)
        return request("POST", "/orders", body)

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(place)
        second = executor.submit(place)

        orders = [
            first.result(timeout=30),
            second.result(timeout=30),
        ]

    # Both requests must return the same order.
    assert orders[0]["id"] == orders[1]["id"]

    # Both requests must reference the same confirmation.
    assert orders[0]["confirmation_id"] == preview["id"]
    assert orders[1]["confirmation_id"] == preview["id"]

    history = request("GET", "/orders")

    # Exactly one order must exist for this account.
    assert len(history) == 1
    assert history[0]["id"] == orders[0]["id"]

    tracked = request(
        "GET",
        f"/orders/{orders[0]['id']}",
    )

    # Concurrent requests must not create duplicate items.
    assert len(tracked["items"]) == 1
    assert tracked["items"][0]["quantity"] == 1

    # Only one initial order event must exist.
    assert [event["status"] for event in tracked["events"]] == [
        "PLACED",
    ]


def test_simulator_complete_lifecycle(
    commerce,
    commerce_database,
):
    from uuid import UUID

    from sqlalchemy import update

    from app.services.commerce_service import O
    from app.services.order_simulator import advance_due

    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {
            "dish_id": dishes[0]["id"],
            "quantity": 1,
        },
    )

    preview = request("POST", "/orders/preview")

    order = request(
        "POST",
        "/orders",
        {
            "confirmation_id": preview["id"],
            "approved": True,
        },
    )

    oid = UUID(order["id"])

    assert order["status"] == "PLACED"

    expected_statuses = [
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]

    for expected_status in expected_statuses:
        with commerce_database.begin() as session:
            result = session.execute(
                update(O).where(O.c.id == oid).values(next_transition_at=O.c.placed_at)
            )

            assert result.rowcount == 1, (
                f"Failed to update transition timestamp for order {oid}"
            )

        advance_due()

        tracked = request(
            "GET",
            f"/orders/{oid}",
        )

        assert tracked["status"] == expected_status, (
            f"Expected {expected_status}, received {tracked['status']}"
        )

    assert [event["status"] for event in tracked["events"]] == [
        "PLACED",
        *expected_statuses,
    ]

    assert [event["sequence_no"] for event in tracked["events"]] == [1, 2, 3, 4, 5]

    assert tracked["delivered_at"] is not None
    assert tracked["cancelled_at"] is None
    assert tracked["next_transition_at"] is None

    # Terminal orders must not advance again.
    advance_due()

    final_order = request(
        "GET",
        f"/orders/{oid}",
    )

    assert final_order["status"] == "DELIVERED"
    assert len(final_order["events"]) == 5

    # Delivered orders cannot be cancelled.
    request(
        "POST",
        f"/orders/{oid}/cancel",
        {},
        expected=409,
    )


def test_concurrent_simulator_workers(
    commerce,
    commerce_database,
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from uuid import UUID

    from sqlalchemy import update

    from app.services.commerce_service import O
    from app.services.order_simulator import advance_due

    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {
            "dish_id": dishes[0]["id"],
            "quantity": 1,
        },
    )

    preview = request("POST", "/orders/preview")

    order = request(
        "POST",
        "/orders",
        {
            "confirmation_id": preview["id"],
            "approved": True,
        },
    )

    oid = UUID(order["id"])

    assert order["status"] == "PLACED"

    with commerce_database.begin() as session:
        result = session.execute(
            update(O).where(O.c.id == oid).values(next_transition_at=O.c.placed_at)
        )

        assert result.rowcount == 1, f"Failed to schedule order {oid}"

    barrier = Barrier(2)

    def run_worker():
        barrier.wait(timeout=10)
        return advance_due()

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(run_worker)
        second = executor.submit(run_worker)

        first.result(timeout=30)
        second.result(timeout=30)

    tracked = request(
        "GET",
        f"/orders/{oid}",
    )

    assert tracked["status"] == "ACCEPTED"

    assert [event["status"] for event in tracked["events"]] == [
        "PLACED",
        "ACCEPTED",
    ]

    assert len(tracked["events"]) == 2

    assert [event["sequence_no"] for event in tracked["events"]] == [1, 2]

    assert tracked["events"][1]["previous_status"] == "PLACED"

    assert tracked["next_transition_at"] is not None


def test_expired_confirmation(
    commerce,
    commerce_database,
):
    from datetime import datetime, timedelta
    from uuid import UUID

    from sqlalchemy import select, update

    from app.models.order_confirmation import OrderConfirmation

    request, _, _, dishes = commerce

    request(
        "POST",
        "/cart/items",
        {
            "dish_id": dishes[0]["id"],
            "quantity": 1,
        },
    )

    preview = request("POST", "/orders/preview")

    table = OrderConfirmation.__table__
    confirmation_id = UUID(preview["id"])
    now = datetime.now(UTC)

    with commerce_database.begin() as session:
        result = session.execute(
            update(table)
            .where(table.c.id == confirmation_id)
            .values(
                created_at=now - timedelta(minutes=10),
                expires_at=now - timedelta(minutes=5),
            )
        )

        # Ensure the confirmation was actually modified.
        assert result.rowcount == 1, f"Failed to expire confirmation {confirmation_id}"

    # Independently verify the committed expiration timestamp.
    with commerce_database() as session:
        expires_at = session.execute(
            select(table.c.expires_at).where(table.c.id == confirmation_id)
        ).scalar_one()

        assert expires_at < datetime.now(UTC)

    # Expired confirmations must not permit order placement.
    request(
        "POST",
        "/orders",
        {
            "confirmation_id": preview["id"],
            "approved": True,
        },
        expected=409,
    )

    # Rejected placement must preserve the cart.
    cart = request("GET", "/cart")

    assert cart["items"]
    assert len(cart["items"]) == 1
    assert cart["items"][0]["quantity"] == 1

    # No order should have been created.
    assert not request("GET", "/orders")
