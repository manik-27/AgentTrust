import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def register_agent(client):
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    response = client.post(
        "/api/v1/agents/",
        json={
            "name": "Rate Limit Test Agent",
            "description": "Authentication rate limit test",
            "public_key": public_key,
        },
    )
    assert response.status_code == 201
    return response.json()["id"], private_key


def test_challenge_rate_limit(client):
    agent_id, _ = register_agent(client)

    for _ in range(5):
        response = client.post(
            f"/api/v1/auth/challenge/{agent_id}"
        )
        assert response.status_code == 200

    blocked = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    )

    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"


def test_verify_rate_limit(client):
    agent_id, _ = register_agent(client)
    payload = {
        "challenge": "invalid-challenge-value",
        "signature": base64.b64encode(b"invalid-signature").decode("ascii"),
    }

    for _ in range(5):
        response = client.post(
            f"/api/v1/auth/verify/{agent_id}",
            json=payload,
        )
        assert response.status_code == 401

    blocked = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json=payload,
    )

    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"
