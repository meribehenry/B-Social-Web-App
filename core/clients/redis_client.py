from django.conf import settings
import redis.asyncio as async_redis
import redis
 

_sync_pool = None
_async_pool = None

 
def get_redis_client(redis_url="", use_async_redis=False) -> redis.Redis | async_redis.Redis:

    """ 
    Shared connection pool call this, never redis.Redis() or redis.asyncio.Redis directly.\n 
    Default to 'redis://127.0.0.1:6379/0' if no redis url is passed
    """

    global _sync_pool, _async_pool

    if redis_url == "":
        redis_url = "redis://127.0.0.1:6379/0"

    if use_async_redis:

        if _async_pool is None:
            _async_pool = async_redis.ConnectionPool.from_url(redis_url)

        return async_redis.Redis(connection_pool=_async_pool)

    if _sync_pool is None:
        _sync_pool = redis.ConnectionPool.from_url(redis_url)

    return redis.Redis(connection_pool=_sync_pool)


def get_rate_limit_redis_client(use_async_redis=False) -> redis.Redis | async_redis.Redis:
    """This is for rate limiting"""
    return (
        get_redis_client(redis_url=settings.REDIS_RATE_LIMIT_URL) if not use_async_redis 
        else get_redis_client(redis_url=settings.REDIS_RATE_LIMIT_URL, use_async_redis=use_async_redis)
        )


def get_app_redis_client(use_async_redis=False) -> redis.Redis | async_redis.Redis:
    """ This is for application process (eg. cache, notification pub/sub, etc.) """
    return (
        get_redis_client(redis_url=settings.REDIS_APP_URL) if not use_async_redis 
        else get_redis_client(redis_url=settings.REDIS_APP_URL, use_async_redis=use_async_redis)
        )


def get_analytics_redis_client(use_async_redis=False) -> redis.Redis | async_redis.Redis:
    """This is for analytics"""
    return (
        get_redis_client(redis_url=settings.REDIS_ANALYTICS_URL) if not use_async_redis 
        else get_redis_client(redis_url=settings.REDIS_ANALYTICS_URL, use_async_redis=use_async_redis)
        )

