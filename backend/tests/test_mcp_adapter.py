import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.mcp import server


@pytest.mark.parametrize(
    "headers,status",
    [
        ({}, 401),
        ({"Authorization": "Basic abc"}, 401),
        ({"Authorization": "Bearer abc", "Origin": "https://evil.example"}, 403),
    ],
)
def test_mcp_gate(headers, status):
    with TestClient(app) as client:
        assert client.post("/mcp", headers=headers, json={}).status_code == status


def test_mcp_invalid_token(monkeypatch):
    def reject(token):
        raise HTTPException(401)

    monkeypatch.setattr(server, "validate_token", reject)
    with TestClient(app) as client:
        assert (
            client.post(
                "/mcp", headers={"Authorization": "Bearer invalid"}, json={}
            ).status_code
            == 401
        )


def test_mcp_missing_context():
    with pytest.raises(server.ToolError, match="INVALID_ARGUMENT_OR_CONTEXT"):
        server.invoke(lambda **kwargs: None)


def test_mcp_repeated_application_lifespan():
    """MCP must support repeated application startup cycles."""
    for _ in range(3):
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200

            response = client.post("/mcp", json={})
            assert response.status_code == 401
