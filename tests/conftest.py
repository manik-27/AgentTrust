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
from app.services.rate_limit import RateLimiter, get_rate_limiter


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

    fake_redis = fakeredis.FakeRedis(decode_responses=True)
    fake_challenge_store = ChallengeStore(fake_redis)
    fake_rate_limiter = RateLimiter(fake_redis)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_challenge_store] = (
        lambda: fake_challenge_store
    )
    app.dependency_overrides[get_rate_limiter] = (
        lambda: fake_rate_limiter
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
        app.dependency_overrides.pop(get_rate_limiter, None)
        Base.metadata.drop_all(bind=test_engine)
