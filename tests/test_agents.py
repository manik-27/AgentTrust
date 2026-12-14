import pytest
import fakeredis
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.services.challenge import ChallengeStore, get_challenge_store

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)


def generate_public_key():
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")


def make_payload(name="Test Agent"):
    return {
        "name": name,
        "description": "Automated test agent",
        "public_key": generate_public_key(),
    }


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=test_engine)
    fake_challenge_store = ChallengeStore(
        fakeredis.FakeRedis(decode_responses=True)
    )
    app.dependency_overrides[get_challenge_store] = (
        lambda: fake_challenge_store
    )
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_challenge_store, None)
        Base.metadata.drop_all(bind=test_engine)


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_agent(client):
    payload = make_payload()
    response = client.post("/api/v1/agents/", json=payload)

    assert response.status_code == 201
    assert response.json()["name"] == payload["name"]
    assert response.json()["is_active"] is True


def test_duplicate_agent_rejected(client):
    payload = make_payload("Duplicate Test Agent")
    first = client.post("/api/v1/agents/", json=payload)
    second = client.post("/api/v1/agents/", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_invalid_agent_rejected(client):
    response = client.post(
        "/api/v1/agents/",
        json={"name": "A", "public_key": "short"},
    )
    assert response.status_code == 422


def test_unknown_agent_returns_404(client):
    response = client.get(
        "/api/v1/agents/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404


def test_list_agents(client):
    payload = make_payload("List Test Agent")
    client.post("/api/v1/agents/", json=payload)

    response = client.get("/api/v1/agents/")

    assert response.status_code == 200
    assert any(agent["name"] == payload["name"] for agent in response.json())


def test_get_existing_agent(client):
    created = client.post(
        "/api/v1/agents/",
        json=make_payload("Get Test Agent"),
    )
    agent_id = created.json()["id"]

    response = client.get(f"/api/v1/agents/{agent_id}")

    assert response.status_code == 200
    assert response.json()["id"] == agent_id


def test_deactivate_agent(client):
    created = client.post(
        "/api/v1/agents/",
        json=make_payload("Deactivate Test Agent"),
    )
    agent_id = created.json()["id"]

    response = client.delete(f"/api/v1/agents/{agent_id}")
    assert response.status_code == 204

    retrieved = client.get(f"/api/v1/agents/{agent_id}")
    assert retrieved.status_code == 200
    assert retrieved.json()["is_active"] is False


def test_rejects_invalid_pem_public_key(client):
    payload = make_payload("Invalid Key Agent")
    payload["public_key"] = "not-a-valid-pem-key"

    response = client.post("/api/v1/agents/", json=payload)

    assert response.status_code == 422


def test_rejects_non_ed25519_public_key(client):
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    payload = make_payload("RSA Test Agent")
    payload["public_key"] = public_key

    response = client.post("/api/v1/agents/", json=payload)

    assert response.status_code == 422


def test_authentication_challenge_and_verification(client):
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
            "name": "Authentication Test Agent",
            "description": "Testing authentication",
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
    message = f"{agent_id}:{challenge}"

    signature = base64.b64encode(
        private_key.sign(message.encode("utf-8"))
    ).decode("ascii")

    verification = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )

    assert verification.status_code == 200
    assert verification.json()["authenticated"] is True

    replay = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": signature,
        },
    )
    assert replay.status_code == 401


def test_authentication_rejects_wrong_signature(client):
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
            "name": "Wrong Signature Agent",
            "description": "Testing invalid signatures",
            "public_key": public_key,
        },
    )
    agent_id = created.json()["id"]

    challenge = client.post(
        f"/api/v1/auth/challenge/{agent_id}"
    ).json()["challenge"]

    wrong_key = Ed25519PrivateKey.generate()
    signature = wrong_key.sign(
        f"{agent_id}:{challenge}".encode("utf-8")
    )

    import base64

    response = client.post(
        f"/api/v1/auth/verify/{agent_id}",
        json={
            "challenge": challenge,
            "signature": base64.b64encode(signature).decode("ascii"),
        },
    )

    assert response.status_code == 401
