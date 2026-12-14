import secrets

import redis

from app.core.config import settings


class ChallengeStore:
    def __init__(self, redis_client=None):
        self.redis = (
            redis_client
            if redis_client is not None
            else redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
            )
        )

    def create(self, agent_id: str, ttl: int = 60) -> str:
        challenge = secrets.token_urlsafe(32)
        self.redis.setex(
            f"agent:challenge:{agent_id}",
            ttl,
            challenge,
        )
        return challenge

    def consume(self, agent_id: str, challenge: str) -> bool:
        key = f"agent:challenge:{agent_id}"
        stored = self.redis.get(key)

        if stored is None or not secrets.compare_digest(stored, challenge):
            return False

        self.redis.delete(key)
        return True


challenge_store = ChallengeStore()


def get_challenge_store() -> ChallengeStore:
    return challenge_store
