"""Preference, address and user-isolation integration tests."""

from uuid import uuid4

import pytest


def create_account(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"{uuid4().hex}@example.test",
            "full_name": "Test Account",
            "password": "StrongTestPassword123!",
        },
    )

    assert response.status_code == 201

    return {"Authorization": (f"Bearer {response.json()['access_token']}")}


@pytest.fixture
def headers(api_client):
    return create_account(api_client)


def address_payload(**overrides):
    payload = {
        "label": "Home",
        "recipient_name": "Test User",
        "address_line1": "Test Delivery Address",
        "city": "Bengaluru",
        "latitude": "12.971600",
        "longitude": "77.594600",
        "is_default": False,
    }

    payload.update(overrides)

    return payload


def preference_payload(**overrides):
    payload = {
        "diet": "jain",
        "city": "Mumbai",
        "default_budget": "750.00",
        "allergens": ["peanut", "dairy"],
    }

    payload.update(overrides)

    return payload


def add_address(client, headers, **overrides):
    response = client.post(
        "/api/addresses",
        headers=headers,
        json=address_payload(**overrides),
    )

    assert response.status_code == 201

    return response.json()


def test_default_preferences(api_client, headers):
    response = api_client.get(
        "/api/users/me/preferences",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["diet"] == "veg"
    assert float(data["default_budget"]) == 500
    assert data["allergens"] == []
    assert data["version"] == 1


def test_update_preferences(api_client, headers):
    response = api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=preference_payload(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["diet"] == "jain"
    assert data["city"] == "Mumbai"
    assert data["allergens"] == ["dairy", "peanut"]
    assert float(data["default_budget"]) == 750
    assert data["version"] == 2


def test_identical_preferences_preserve_version(
    api_client,
    headers,
):
    payload = preference_payload()

    first = api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=payload,
    ).json()

    second = api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=payload,
    ).json()

    assert first["version"] == second["version"]


def test_remove_allergen_restrictions(
    api_client,
    headers,
):
    api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=preference_payload(),
    )

    response = api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=preference_payload(allergens=[]),
    )

    assert response.status_code == 200
    assert response.json()["allergens"] == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"diet": "unknown"},
        {"city": "unknown"},
        {"default_budget": -1},
        {"allergens": ["unknown"]},
        {"allergens": ["peanut", "peanut"]},
        {"user_id": str(uuid4())},
    ],
)
def test_invalid_preferences(
    api_client,
    headers,
    overrides,
):
    response = api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=preference_payload(**overrides),
    )

    assert response.status_code == 422


def test_allergen_catalogue(api_client, headers):
    response = api_client.get(
        "/api/allergens",
        headers=headers,
    )

    assert response.status_code == 200

    assert {row["code"] for row in response.json()} == {
        "dairy",
        "gluten",
        "soy",
        "peanut",
        "tree_nut",
        "egg",
        "shellfish",
    }


def test_first_address_is_default(api_client, headers):
    address = add_address(api_client, headers)

    assert address["is_default"] is True
    assert address["is_active"] is True
    assert address["version"] == 1


def test_list_addresses(api_client, headers):
    add_address(api_client, headers)

    add_address(
        api_client,
        headers,
        label="Work",
    )

    response = api_client.get(
        "/api/addresses",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_address_read(api_client, headers):
    address = add_address(api_client, headers)

    response = api_client.get(
        f"/api/addresses/{address['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == address["id"]


def test_address_update(api_client, headers):
    address = add_address(api_client, headers)

    response = api_client.patch(
        f"/api/addresses/{address['id']}",
        headers=headers,
        json={
            "label": "Updated Home",
            "address_line1": "Updated Address",
        },
    )

    assert response.status_code == 200
    assert response.json()["label"] == "Updated Home"
    assert response.json()["version"] == 2


def test_default_address_switch(api_client, headers):
    first = add_address(api_client, headers)

    second = add_address(
        api_client,
        headers,
        label="Work",
    )

    response = api_client.put(
        f"/api/addresses/{second['id']}/default",
        headers=headers,
    )

    assert response.status_code == 200

    addresses = api_client.get(
        "/api/addresses",
        headers=headers,
    ).json()

    defaults = [row["id"] for row in addresses if row["is_default"]]

    assert defaults == [second["id"]]
    assert first["id"] != second["id"]


def test_create_new_default(api_client, headers):
    first = add_address(api_client, headers)

    second = add_address(
        api_client,
        headers,
        label="Work",
        is_default=True,
    )

    assert second["is_default"]

    old = api_client.get(
        f"/api/addresses/{first['id']}",
        headers=headers,
    ).json()

    assert not old["is_default"]


def test_delete_address(api_client, headers):
    address = add_address(api_client, headers)

    response = api_client.delete(
        f"/api/addresses/{address['id']}",
        headers=headers,
    )

    assert response.status_code == 204

    response = api_client.get(
        "/api/addresses",
        headers=headers,
    )

    assert response.json() == []


def test_delete_default_promotes_another_address(
    api_client,
    headers,
):
    first = add_address(api_client, headers)

    second = add_address(
        api_client,
        headers,
        label="Work",
    )

    api_client.delete(
        f"/api/addresses/{first['id']}",
        headers=headers,
    )

    remaining = api_client.get(
        "/api/addresses",
        headers=headers,
    ).json()

    assert len(remaining) == 1
    assert remaining[0]["id"] == second["id"]
    assert remaining[0]["is_default"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"latitude": 100},
        {"longitude": 200},
        {"city": "unknown"},
        {"address_line1": ""},
        {"recipient_name": ""},
        {"user_id": str(uuid4())},
    ],
)
def test_invalid_address(api_client, headers, overrides):
    response = api_client.post(
        "/api/addresses",
        headers=headers,
        json=address_payload(**overrides),
    )

    assert response.status_code == 422


def test_address_update_rejects_null(
    api_client,
    headers,
):
    address = add_address(api_client, headers)

    response = api_client.patch(
        f"/api/addresses/{address['id']}",
        headers=headers,
        json={"label": None},
    )

    assert response.status_code == 422


def test_preferences_are_isolated(api_client, headers):
    second_headers = create_account(api_client)

    api_client.put(
        "/api/users/me/preferences",
        headers=headers,
        json=preference_payload(),
    )

    second_profile = api_client.get(
        "/api/users/me/preferences",
        headers=second_headers,
    ).json()

    assert second_profile["diet"] == "veg"
    assert second_profile["allergens"] == []


@pytest.mark.parametrize(
    ("method", "suffix", "payload"),
    [
        ("GET", "", None),
        ("PATCH", "", {"label": "Unauthorized"}),
        ("DELETE", "", None),
        ("PUT", "/default", None),
    ],
)
def test_cross_user_address_access_denied(
    api_client,
    headers,
    method,
    suffix,
    payload,
):
    address = add_address(api_client, headers)

    second_headers = create_account(api_client)

    response = api_client.request(
        method,
        f"/api/addresses/{address['id']}{suffix}",
        headers=second_headers,
        json=payload,
    )

    assert response.status_code == 404


def test_address_lists_are_isolated(
    api_client,
    headers,
):
    add_address(api_client, headers)

    second_headers = create_account(api_client)

    response = api_client.get(
        "/api/addresses",
        headers=second_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "path",
    [
        "/api/users/me/preferences",
        "/api/allergens",
        "/api/addresses",
    ],
)
def test_protected_endpoints(api_client, path):
    response = api_client.get(path)

    assert response.status_code == 401
