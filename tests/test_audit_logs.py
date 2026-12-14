from sqlalchemy import select

from app.models.audit_log import AuditLog
from tests.conftest import TestingSessionLocal
from tests.test_agents import make_payload


def test_agent_registration_creates_audit_log(client):
    response = client.post(
        "/api/v1/agents/",
        json=make_payload("Audit Registration Agent"),
    )

    assert response.status_code == 201
    agent_id = response.json()["id"]

    db = TestingSessionLocal()
    try:
        logs = db.scalars(
            select(AuditLog).where(AuditLog.agent_id == agent_id)
        ).all()

        assert len(logs) == 1
        assert logs[0].event_type == "agent.registered"
        assert logs[0].success is True
    finally:
        db.close()


def test_agent_deactivation_creates_audit_log(client):
    created = client.post(
        "/api/v1/agents/",
        json=make_payload("Audit Deactivation Agent"),
    )

    assert created.status_code == 201
    agent_id = created.json()["id"]

    response = client.delete(f"/api/v1/agents/{agent_id}")
    assert response.status_code == 204

    db = TestingSessionLocal()
    try:
        logs = db.scalars(
            select(AuditLog).where(AuditLog.agent_id == agent_id)
        ).all()

        assert len(logs) == 2
        assert {log.event_type for log in logs} == {
            "agent.registered",
            "agent.deactivated",
        }
    finally:
        db.close()


def test_successful_authentication_creates_audit_log(client):
    import base64

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    created = client.post(
        "/api/v1/agents/",
        json={
            "name": "Audit Authentication Agent",
            "description": "Testing authentication audit",
            "public_key": public_key,
        },
    )
    assert created.status_code == 201
    agent_id = created.json()["id"]

    challenge_response = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    )
    assert challenge_response.status_code == 200

    challenge = challenge_response.json()["challenge"]
    signature = base64.b64encode(
        private_key.sign(f"{agent_id}:{challenge}".encode("utf-8"))
    ).decode("ascii")

    verification = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )
    assert verification.status_code == 200

    db = TestingSessionLocal()
    try:
        logs = db.scalars(
            select(AuditLog).where(AuditLog.agent_id == agent_id)
        ).all()

        event_types = {log.event_type for log in logs}

        assert "auth.challenge_created" in event_types
        assert "auth.succeeded" in event_types
    finally:
        db.close()


def test_invalid_signature_creates_audit_log(client):
    import base64

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    created = client.post(
        "/api/v1/agents/",
        json={
            "name": "Audit Invalid Signature Agent",
            "description": "Testing rejected signatures",
            "public_key": public_key,
        },
    )
    assert created.status_code == 201
    agent_id = created.json()["id"]

    challenge = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    ).json()["challenge"]

    wrong_key = Ed25519PrivateKey.generate()
    signature = base64.b64encode(
        wrong_key.sign(f"{agent_id}:{challenge}".encode("utf-8"))
    ).decode("ascii")

    response = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )
    assert response.status_code == 401

    db = TestingSessionLocal()
    try:
        logs = db.scalars(
            select(AuditLog).where(
                AuditLog.agent_id == agent_id,
                AuditLog.event_type == "auth.signature_rejected",
            )
        ).all()

        assert len(logs) == 1
        assert logs[0].success is False
    finally:
        db.close()
