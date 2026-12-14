import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.core.tokens import verify_access_token


def create_registered_agent(client, name):
    private_key = Ed25519PrivateKey.generate()

    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    response = client.post(
        "/api/v1/agents/",
        json={
            "name": name,
            "description": "Authentication permissions test",
            "public_key": public_key,
        },
    )
    assert response.status_code == 201

    return response.json()["id"], private_key


def authenticate_agent(client, agent_id, private_key, extra_fields=None):
    challenge_response = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    )
    assert challenge_response.status_code == 200

    challenge = challenge_response.json()["challenge"]
    message = f"{agent_id}:{challenge}"

    signature = base64.b64encode(
        private_key.sign(message.encode("utf-8"))
    ).decode("ascii")

    payload = {
        "challenge": challenge,
        "signature": signature,
    }

    if extra_fields:
        payload.update(extra_fields)

    return client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json=payload,
    )


def test_agent_cannot_request_elevated_scopes(client):
    agent_id, private_key = create_registered_agent(
        client,
        "Scope Escalation Test Agent",
    )

    response = authenticate_agent(
        client,
        agent_id,
        private_key,
        {"scopes": ["agents:execute", "agents:write"]},
    )

    assert response.status_code == 422


def test_authentication_uses_server_assigned_scopes(client):
    agent_id, private_key = create_registered_agent(
        client,
        "Default Permissions Test Agent",
    )

    response = authenticate_agent(
        client,
        agent_id,
        private_key,
    )

    assert response.status_code == 200
    assert response.json()["scopes"] == ["agents:read"]

    token_payload = verify_access_token(
        response.json()["access_token"]
    )
    assert token_payload["scopes"] == ["agents:read"]
