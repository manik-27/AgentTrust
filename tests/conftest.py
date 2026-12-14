import pytest
import fakeredis

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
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


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=test_engine)

    fake_challenge_store = ChallengeStore(
        fakeredis.FakeRedis(decode_responses=True)
    )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_challenge_store] = (
        lambda: fake_challenge_store
    )

    try:
        with TestClient(
            app,
            headers={"X-Admin-Key": settings.ADMIN_API_KEY},
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_challenge_store, None)
        Base.metadata.drop_all(bind=test_engine)
