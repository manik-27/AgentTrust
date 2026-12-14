import redis

from app.core.config import settings


class RateLimiter:
    def __init__(self, redis_client=None):
        self.redis = (
            redis_client
            if redis_client is not None
            else redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
            )
        )

    def allow(
        self,
        key: str,
        limit: int = 5,
        window_seconds: int = 60,
    ) -> bool:
        count = self.redis.incr(key)

        if count == 1:
            self.redis.expire(key, window_seconds)

        return count <= limit


rate_limiter = RateLimiter()


def get_rate_limiter() -> RateLimiter:
    return rate_limiter
