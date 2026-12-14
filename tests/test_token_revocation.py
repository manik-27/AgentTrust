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


def test_deactivated_agent_token_is_rejected(client):
    agent_id = create_agent(
        client,
        "Revoked Agent",
        ["agents:read"],
    )
    token = create_access_token(agent_id, ["agents:read"])

    deactivate = client.delete(f"/api/v1/agents/{agent_id}")
    assert deactivate.status_code == 204

    response = client.get(
        "/api/v1/protected/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_token_is_rejected_after_scope_reduction(client):
    agent_id = create_agent(
        client,
        "Scope Reduction Agent",
        ["agents:read", "agents:execute"],
    )
    token = create_access_token(agent_id, ["agents:read", "agents:execute"])

    update = client.patch(
        f"/api/v1/agents/{agent_id}/scopes",
        json={"scopes": ["agents:read"]},
    )
    assert update.status_code == 200

    response = client.post(
        "/api/v1/protected/execute",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401
