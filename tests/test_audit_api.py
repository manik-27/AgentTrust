from app.core.tokens import create_access_token
from tests.test_agents import make_payload


def create_agent(client, name):
    response = client.post(
        "/api/v1/agents/",
        json=make_payload(name),
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_audit_api_requires_authentication(client):
    response = client.get("/api/v1/audit/logs")
    assert response.status_code == 401


def test_audit_api_returns_logs(client):
    agent_id = create_agent(client, "Audit API Agent")
    token = create_access_token(agent_id, ["agents:read"])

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
    agent_id = create_agent(client, "Audit Filter Agent")
    token = create_access_token(agent_id, ["agents:read"])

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
    agent_ids = [
        create_agent(client, f"Audit Pagination Agent {index}")
        for index in range(3)
    ]
    token = create_access_token(agent_ids[0], ["agents:read"])

    response = client.get(
        "/api/v1/audit/admin/logs?limit=2&offset=0",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert data["total"] == 3


def test_agent_cannot_access_another_agents_audit_logs(client):
    own_agent_id = create_agent(client, "Own Audit Agent")
    other_agent_id = create_agent(client, "Other Audit Agent")
    token = create_access_token(own_agent_id, ["agents:read"])

    response = client.get(
        f"/api/v1/audit/logs?agent_id={other_agent_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_audit_endpoint_rejects_invalid_key(client):
    response = client.get(
        "/api/v1/audit/admin/logs",
        headers={"X-Admin-Key": "invalid-admin-key"},
    )

    assert response.status_code == 401
