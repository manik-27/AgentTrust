from tests.test_agents import make_payload


def create_agent(client):
    response = client.post(
        "/api/v1/agents/",
        json=make_payload("Permission Test Agent"),
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_admin_can_assign_agent_scopes(client):
    agent_id = create_agent(client)

    response = client.patch(
        f"/api/v1/agents/{agent_id}/scopes",
        json={"scopes": ["agents:read", "agents:execute"]},
    )

    assert response.status_code == 200
    assert response.json()["scopes"] == [
        "agents:read",
        "agents:execute",
    ]


def test_invalid_scope_assignment_is_rejected(client):
    agent_id = create_agent(client)

    response = client.patch(
        f"/api/v1/agents/{agent_id}/scopes",
        json={"scopes": ["agents:admin"]},
    )

    assert response.status_code == 422


def test_scope_assignment_requires_admin_key(client):
    agent_id = create_agent(client)

    response = client.patch(
        f"/api/v1/agents/{agent_id}/scopes",
        json={"scopes": ["agents:read"]},
        headers={"X-Admin-Key": ""},
    )

    assert response.status_code == 401
