"""
SynthAI Pro - Redis Cache Module
Async Redis caching for query results with TTL support.
"""

import json
import logging
from typing import Any, Optional
from functools import wraps

logger = logging.getLogger(__name__)

_redis_client = None


async def get_redis():
    """Get or create async Redis client."""
    global _redis_client
    if _redis_client is None:
        try:
            import redis.asyncio as aioredis
            from app.config import settings
            _redis_client = aioredis.from_url(
                str(settings.redis_url),
                encoding="utf-8",
                decode_responses=True,
            )
            # Test connection
            await _redis_client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.warning("Redis not available, caching disabled: %s", e)
            _redis_client = None
    return _redis_client


async def cache_get(key: str) -> Optional[Any]:
    """Get value from cache. Returns None if not found or Redis unavailable."""
    try:
        redis = await get_redis()
        if redis is None:
            return None
        value = await redis.get(key)
        if value is None:
            return None
        return json.loads(value)
    except Exception as e:
        logger.debug("Cache get failed for key %s: %s", key, e)
        return None


async def cache_set(key: str, value: Any, ttl: int = 300) -> bool:
    """Set value in cache with TTL in seconds. Returns False if Redis unavailable."""
    try:
        redis = await get_redis()
        if redis is None:
            return False
        serialized = json.dumps(value, default=str)
        await redis.setex(key, ttl, serialized)
        return True
    except Exception as e:
        logger.debug("Cache set failed for key %s: %s", key, e)
        return False


async def cache_delete(key: str) -> bool:
    """Delete a key from cache."""
    try:
        redis = await get_redis()
        if redis is None:
            return False
        await redis.delete(key)
        return True
    except Exception as e:
        logger.debug("Cache delete failed for key %s: %s", key, e)
        return False


async def cache_delete_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern. Returns count deleted."""
    try:
        redis = await get_redis()
        if redis is None:
            return 0
        keys = await redis.keys(pattern)
        if keys:
            return await redis.delete(*keys)
        return 0
    except Exception as e:
        logger.debug("Cache delete pattern failed for %s: %s", pattern, e)
        return 0


async def cache_invalidate_workspace(workspace_id: str) -> None:
    """Invalidate all cache entries for a workspace."""
    await cache_delete_pattern(f"*:{workspace_id}:*")
    await cache_delete_pattern(f"analytics:*:{workspace_id}:*")
