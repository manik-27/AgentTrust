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
