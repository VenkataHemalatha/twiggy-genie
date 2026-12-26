import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "Twiggy Genie"
    assert data["status"] == "running"
    assert data["docs"] == "/docs"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "Twiggy Genie"


def test_readiness_database_available(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.api.routes.health.check_database_connection",
        lambda: True,
    )

    response = client.get("/ready")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }


def test_readiness_database_unavailable(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.api.routes.health.check_database_connection",
        lambda: False,
    )

    response = client.get("/ready")

    assert response.status_code == 503

    assert response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }


def test_openapi_schema(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    assert "/" in paths
    assert "/health" in paths
    assert "/ready" in paths


def test_allowed_cors_origin(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_disallowed_cors_origin(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400

    assert "access-control-allow-origin" not in response.headers
