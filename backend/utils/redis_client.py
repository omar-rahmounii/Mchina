import redis

from config import settings

# Create a global Redis connection pool with timeouts so outages trigger DB fallback cleanly
redis_pool = redis.ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=settings.REDIS_CONNECT_TIMEOUT,
    socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
)


def get_redis():
    """
    Returns a Redis client instance from the connection pool.
    """
    return redis.Redis(connection_pool=redis_pool)
