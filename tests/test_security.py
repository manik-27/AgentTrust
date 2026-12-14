from app.core.tokens import create_access_token
from tests.test_agents import make_payload


def create_agent(client, name, scopes):
    response = client.post(
        "/api/v1/agents/",
        json=make_payload(name),
    )
    assert response.status_code == 201

    agent_id = response.json()["id"]

    if scopes != ["agents:read"]:
        update = client.patch(
            f"/api/v1/agents/{agent_id}/scopes",
            json={"scopes": scopes},
        )
        assert update.status_code == 200

    return agent_id


def test_profile_rejects_missing_token(client):
    response = client.get("/api/v1/protected/profile")
    assert response.status_code == 401


def test_profile_accepts_read_scope(client):
    agent_id = create_agent(
        client, "Profile Read Agent", ["agents:read"]
    )
    token = create_access_token(agent_id, ["agents:read"])

    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["agent_id"] == agent_id


def test_profile_rejects_insufficient_scope(client):
    agent_id = create_agent(
        client, "Profile Execute Agent", ["agents:execute"]
    )
    token = create_access_token(agent_id, ["agents:execute"])

    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_execute_requires_execute_scope(client):
    agent_id = create_agent(
        client, "Execute Read Agent", ["agents:read"]
    )
    token = create_access_token(agent_id, ["agents:read"])

    response = client.post(
        "/api/v1/protected/execute",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_execute_accepts_execute_scope(client):
    agent_id = create_agent(
        client, "Execute Allowed Agent", ["agents:execute"]
    )
    token = create_access_token(agent_id, ["agents:execute"])

    response = client.post(
        "/api/v1/protected/execute",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["agent_id"] == agent_id


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert response.status_code == 401
