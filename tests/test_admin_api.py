def test_agent_management_rejects_missing_admin_key(client):
    response = client.get(
        "/api/v1/agents/",
        headers={"X-Admin-Key": ""},
    )
    assert response.status_code == 401


def test_agent_management_rejects_invalid_admin_key(client):
    response = client.get(
        "/api/v1/agents/",
        headers={"X-Admin-Key": "invalid-admin-key"},
    )
    assert response.status_code == 401


def test_agent_management_accepts_admin_key(client):
    response = client.get("/api/v1/agents/")
    assert response.status_code == 200
