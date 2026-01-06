
"""
Rate Limiting Middleware
Handles Redis-based rate limiting
"""
import redis.asyncio as redis
from typing import Optional
import logging

from shared.config.settings import settings

logger = logging.getLogger(__name__)

async def check_rate_limit(
    redis_client: Optional[redis.Redis],
    user_id: str,
    limit: int = None,
    window: int = None
) -> bool:
    """
    Redis 기반 Rate Limiting
    시스템 보호를 위한 요청 제한
    """
    if not redis_client:
        logger.warning("⚠️ Redis not available, skipping rate limit")
        return True

    limit = limit or settings.RATE_LIMIT_PER_MINUTE
    window = window or settings.RATE_LIMIT_WINDOW

    key = f"rate_limit:{user_id}"

    try:
        current = await redis_client.get(key)

        if current is None:
            await redis_client.setex(key, window, 1)
            return True

        if int(current) >= limit:
            logger.warning(f"⚠️ Rate limit exceeded for user {user_id}")
            return False

        await redis_client.incr(key)
        return True

    except Exception as e:
        logger.error(f"❌ Rate limit check error: {str(e)}")
        return True  # Fail open
