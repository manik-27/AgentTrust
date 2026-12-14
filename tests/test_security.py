import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.tokens import create_access_token


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_profile_rejects_missing_token(client):
    response = client.get("/api/v1/protected/profile")
    assert response.status_code == 401


def test_profile_accepts_read_scope(client):
    token = create_access_token("agent-123", ["agents:read"])

    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["agent_id"] == "agent-123"


def test_profile_rejects_insufficient_scope(client):
    token = create_access_token("agent-123", ["agents:execute"])

    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_execute_requires_execute_scope(client):
    token = create_access_token("agent-123", ["agents:read"])

    response = client.post(
        "/api/v1/protected/execute",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_execute_accepts_execute_scope(client):
    token = create_access_token("agent-123", ["agents:execute"])

    response = client.post(
        "/api/v1/protected/execute",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["agent_id"] == "agent-123"


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401
