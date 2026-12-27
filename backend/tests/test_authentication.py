"""Authentication, token and evaluation contract tests."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    TOKEN_AUDIENCE,
    TOKEN_ISSUER,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

settings = get_settings()


def register_account(client, **overrides):
    payload = {
        "email": f"{uuid4().hex}@example.test",
        "full_name": "Test User",
        "password": "StrongTestPassword123!",
    }

    payload.update(overrides)

    response = client.post(
        "/api/auth/register",
        json=payload,
    )

    return response, payload


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_password_hashing():
    password = "StrongTestPassword123!"

    hashed = hash_password(password)

    assert hashed.startswith("$argon2id$")
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_hash_uses_unique_salt():
    password = "StrongTestPassword123!"

    assert hash_password(password) != hash_password(password)


def test_token_round_trip():
    user_id = uuid4()

    token = create_access_token(
        user_id,
        token_version=2,
    )

    assert decode_access_token(token) == (
        user_id,
        2,
    )


def test_invalid_token_rejected():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid-token")


def test_expired_token_rejected():
    now = datetime.now(UTC)

    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "ver": 0,
            "type": "access",
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE,
            "iat": now - timedelta(hours=2),
            "nbf": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
            "jti": str(uuid4()),
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_registration(api_client):
    response, payload = register_account(api_client)

    assert response.status_code == 201

    data = response.json()

    assert data["user"]["email"] == payload["email"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert "password_hash" not in data["user"]


def test_duplicate_email(api_client):
    first, payload = register_account(api_client)

    assert first.status_code == 201

    second = api_client.post(
        "/api/auth/register",
        json=payload,
    )

    assert second.status_code == 409


def test_email_normalization(api_client):
    response, _ = register_account(
        api_client,
        email=f"{uuid4().hex.upper()}@EXAMPLE.TEST",
    )

    assert response.status_code == 201

    email = response.json()["user"]["email"]

    assert email == email.lower()


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "invalid-email"},
        {"password": "short"},
        {"full_name": " "},
        {"is_eval_user": True},
    ],
)
def test_invalid_registration(api_client, overrides):
    response, _ = register_account(
        api_client,
        **overrides,
    )

    assert response.status_code == 422


def test_login(api_client):
    registration, payload = register_account(api_client)

    assert registration.status_code == 201

    response = api_client.post(
        "/api/auth/login",
        json={
            "email": payload["email"],
            "password": payload["password"],
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_wrong_password(api_client):
    registration, payload = register_account(api_client)

    assert registration.status_code == 201

    response = api_client.post(
        "/api/auth/login",
        json={
            "email": payload["email"],
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_unknown_account(api_client):
    response = api_client.post(
        "/api/auth/login",
        json={
            "email": "missing@example.test",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_me_requires_token(api_client):
    response = api_client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(api_client):
    response = api_client.get(
        "/api/auth/me",
        headers=bearer("invalid"),
    )

    assert response.status_code == 401


def test_me_returns_current_user(api_client):
    registration, _ = register_account(api_client)

    data = registration.json()

    response = api_client.get(
        "/api/auth/me",
        headers=bearer(data["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["id"] == data["user"]["id"]


def test_logout_revokes_token(api_client):
    registration, _ = register_account(api_client)

    headers = bearer(registration.json()["access_token"])

    response = api_client.post(
        "/api/auth/logout",
        headers=headers,
    )

    assert response.status_code == 200

    response = api_client.get(
        "/api/auth/me",
        headers=headers,
    )

    assert response.status_code == 401


def test_eval_token_contract(api_client):
    response = api_client.post(
        "/api/eval/token",
        json={
            "diet": "jain",
            "allergens": ["peanut"],
            "city": "Mumbai",
            "budget": 350,
        },
    )

    assert response.status_code == 200
    assert set(response.json()) == {"token"}

    headers = bearer(response.json()["token"])

    user = api_client.get(
        "/api/auth/me",
        headers=headers,
    ).json()

    assert user["is_eval_user"] is True

    preferences = api_client.get(
        "/api/users/me/preferences",
        headers=headers,
    ).json()

    assert preferences["diet"] == "jain"
    assert preferences["city"] == "Mumbai"
    assert preferences["allergens"] == ["peanut"]
    assert float(preferences["default_budget"]) == 350

    addresses = api_client.get(
        "/api/addresses",
        headers=headers,
    ).json()

    assert len(addresses) == 1
    assert addresses[0]["is_default"]
    assert addresses[0]["city"] == "Mumbai"


def test_eval_accounts_are_independent(api_client):
    payload = {
        "diet": "veg",
        "allergens": [],
        "city": "Delhi",
        "budget": 500,
    }

    first = api_client.post(
        "/api/eval/token",
        json=payload,
    ).json()["token"]

    second = api_client.post(
        "/api/eval/token",
        json=payload,
    ).json()["token"]

    first_id, _ = decode_access_token(first)
    second_id, _ = decode_access_token(second)

    assert first_id != second_id


@pytest.mark.parametrize(
    "overrides",
    [
        {"diet": "invalid"},
        {"city": "Unknown"},
        {"budget": -1},
        {"budget": 0},
        {"allergens": ["unknown"]},
        {"allergens": ["peanut", "peanuts"]},
    ],
)
def test_invalid_eval_profiles(api_client, overrides):
    payload = {
        "diet": "veg",
        "allergens": [],
        "city": "Pune",
        "budget": 500,
    }

    payload.update(overrides)

    response = api_client.post(
        "/api/eval/token",
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "diet",
    ["veg", "jain", "eggetarian", "nonveg"],
)
def test_all_supported_eval_diets(api_client, diet):
    response = api_client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "city": "Chennai",
            "allergens": [],
        },
    )

    assert response.status_code == 200


def test_eval_user_cannot_login_with_password(api_client):
    token = api_client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "city": "Delhi",
            "allergens": [],
        },
    ).json()["token"]

    user = api_client.get(
        "/api/auth/me",
        headers=bearer(token),
    ).json()

    response = api_client.post(
        "/api/auth/login",
        json={
            "email": user["email"],
            "password": "StrongTestPassword123!",
        },
    )

    assert response.status_code == 401
