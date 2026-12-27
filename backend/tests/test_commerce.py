import pytest

from app.services.commerce_service import eligible, eta


@pytest.mark.parametrize(
    "diet,veg,jain,expected",
    [
        ("veg", "egg", False, False),
        ("jain", "veg", False, False),
        ("jain", "veg", True, True),
        ("eggetarian", "egg", False, True),
        ("nonveg", "nonveg", False, True),
    ],
)
def test_diet(diet, veg, jain, expected):
    assert eligible(diet, veg, jain, [], []) == expected


def test_allergen():
    assert not eligible("nonveg", "veg", True, ["peanut"], ["peanut"])


def test_eta():
    a = {"latitude": 12, "longitude": 77}
    assert eta(a, a, 15) == 15


def test_order_flow(api_client):
    c = api_client

    def account():
        r = c.post(
            "/api/eval/token",
            json={"diet": "veg", "city": "Bengaluru", "allergens": [], "budget": 500},
        )
        assert r.status_code < 300, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}

    h = account()
    other = account()

    def req(method, path, body=None, headers=h, expected=200):
        r = c.request(method, "/api" + path, headers=headers, json=body)
        assert r.status_code == expected, r.text
        return r.json()

    restaurants = req("GET", "/restaurants")
    assert restaurants
    d = req("GET", f"/restaurants/{restaurants[0]['id']}/menu")[0]
    cart = req("POST", "/cart/items", {"dish_id": d["id"], "quantity": 1})
    assert len(cart["items"]) == 1
    f = req("POST", "/orders/preview")
    fid = f["id"]
    req("POST", "/orders", {"confirmation_id": fid, "approved": False}, expected=400)
    req(
        "POST",
        "/orders",
        {"confirmation_id": fid, "approved": True},
        headers=other,
        expected=404,
    )
    req("PATCH", f"/cart/items/{cart['items'][0]['id']}", {"quantity": 2})
    req("POST", "/orders", {"confirmation_id": fid, "approved": True}, expected=409)
    f = req("POST", "/orders/preview")
    body = {"confirmation_id": f["id"], "approved": True}
    o = req("POST", "/orders", body)
    assert o["status"] == "PLACED"
    assert req("POST", "/orders", body)["id"] == o["id"]
    req("GET", f"/orders/{o['id']}", headers=other, expected=404)
    assert req("POST", f"/orders/{o['id']}/cancel", {})["status"] == "CANCELLED"
    assert not req("GET", "/cart")["items"]
