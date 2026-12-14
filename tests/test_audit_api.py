from app.core.tokens import create_access_token
from tests.conftest import TestingSessionLocal
from tests.test_agents import make_payload


def test_audit_api_requires_authentication(client):
    response = client.get("/api/v1/audit/logs")
    assert response.status_code == 401


def test_audit_api_returns_logs(client):
    created = client.post(
        "/api/v1/agents/",
        json=make_payload("Audit API Agent"),
    )
    assert created.status_code == 201

    token = create_access_token(
        "audit-reader",
        ["agents:read"],
    )

    response = client.get(
        "/api/v1/audit/logs",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total"] >= 1
    assert any(
        item["event_type"] == "agent.registered"
        for item in data["items"]
    )


def test_audit_api_filters_by_event_type(client):
    client.post(
        "/api/v1/agents/",
        json=make_payload("Audit Filter Agent"),
    )

    token = create_access_token(
        "audit-reader",
        ["agents:read"],
    )

    response = client.get(
        "/api/v1/audit/logs?event_type=agent.registered",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert all(
        item["event_type"] == "agent.registered"
        for item in response.json()["items"]
    )


def test_audit_api_pagination(client):
    for index in range(3):
        response = client.post(
            "/api/v1/agents/",
            json=make_payload(f"Audit Pagination Agent {index}"),
        )
        assert response.status_code == 201

    token = create_access_token(
        "audit-reader",
        ["agents:read"],
    )

    response = client.get(
        "/api/v1/audit/logs?limit=2&offset=0",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 2
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert data["total"] == 3
