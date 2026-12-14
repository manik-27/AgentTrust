import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def test_complete_agent_authentication_flow(client):
    # Generate an Ed25519 key pair.
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    # Register the agent.
    registration = client.post(
        "/api/v1/agents/",
        json={
            "name": "End-to-End Authentication Agent",
            "description": "Complete authentication flow test",
            "public_key": public_key,
        },
    )

    assert registration.status_code == 201
    agent_id = registration.json()["id"]

    # Request a one-time challenge.
    challenge_response = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    )

    assert challenge_response.status_code == 200
    challenge = challenge_response.json()["challenge"]

    # Sign the exact challenge message.
    message = f"{agent_id}:{challenge}"
    signature = base64.b64encode(
        private_key.sign(message.encode("utf-8"))
    ).decode("ascii")

    # Verify the signature and obtain a JWT.
    authentication = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )

    assert authentication.status_code == 200
    auth_data = authentication.json()

    assert auth_data["authenticated"] is True
    assert auth_data["agent_id"] == agent_id
    assert auth_data["token_type"] == "bearer"
    assert "agents:read" in auth_data["scopes"]

    # Use the issued JWT on a protected endpoint.
    profile = client.get(
        "/api/v1/protected/profile",
        headers={
            "Authorization": f"Bearer {auth_data['access_token']}"
        },
    )

    assert profile.status_code == 200
    assert profile.json()["agent_id"] == agent_id

    # The same challenge must not be reusable.
    replay = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )

    assert replay.status_code == 401
