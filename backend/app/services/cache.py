import json
import logging
import time
from typing import Any, Optional
import redis.asyncio as redis

from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheManager:
    def __init__(self):
        self._redis: Optional[redis.Redis] = None
        self._is_redis_available: bool = False
        # In-memory fallback if Redis is not running locally
        self._memory_cache: dict[str, tuple[Any, float]] = {}
        self._initialized: bool = False

    def backend_name(self) -> str:
        """Honest label for health checks: is Redis really attached?"""
        return "redis" if self._is_redis_available else "in-memory fallback"

    async def init(self):
        if self._initialized:
            return
        self._initialized = True
        if not settings.REDIS_URL:
            # Explicitly disabled (hosted demo). Use the in-memory cache
            # and say so in the health response.
            self._is_redis_available = False
            logger.info("REDIS_URL is empty. Using in-memory cache.")
            return
        try:
            self._redis = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=1.5
            )
            await self._redis.ping()
            self._is_redis_available = True
            logger.info("Connected to Redis cache successfully.")
        except Exception as e:
            self._is_redis_available = False
            logger.warning(
                f"Redis unavailable ({e}). Falling back to in-memory cache."
            )

    async def close(self):
        if self._redis:
            await self._redis.close()

    async def get(self, key: str) -> Optional[Any]:
        if self._is_redis_available and self._redis:
            try:
                data = await self._redis.get(key)
                if data:
                    return json.loads(data)
                return None
            except Exception as e:
                logger.error(f"Redis get error: {e}")
        
        # Memory fallback
        if key in self._memory_cache:
            value, expiry = self._memory_cache[key]
            if expiry > time.time():
                return value
            else:
                del self._memory_cache[key]
        return None

    async def set(self, key: str, value: Any, ttl_seconds: int = settings.REDIS_CACHE_TTL_SECONDS) -> None:
        if self._is_redis_available and self._redis:
            try:
                await self._redis.set(
                    key,
                    json.dumps(value),
                    ex=ttl_seconds
                )
                return
            except Exception as e:
                logger.error(f"Redis set error: {e}")

        # Memory fallback
        self._memory_cache[key] = (value, time.time() + ttl_seconds)

    async def delete(self, key: str) -> None:
        if self._is_redis_available and self._redis:
            try:
                await self._redis.delete(key)
            except Exception as e:
                logger.error(f"Redis delete error: {e}")

        if key in self._memory_cache:
            del self._memory_cache[key]

    async def check_rate_limit(self, key: str, limit: int = 60, window_seconds: int = 60) -> bool:
        """Simple rate limiter: returns True if allowed, False if exceeded."""
        cache_key = f"ratelimit:{key}"
        if self._is_redis_available and self._redis:
            try:
                current = await self._redis.incr(cache_key)
                if current == 1:
                    await self._redis.expire(cache_key, window_seconds)
                return current <= limit
            except Exception as e:
                # Do not fail open: a broken Redis must not switch the
                # rate limit off. Fall through to the in-memory limiter.
                logger.error(f"Redis rate limit error: {e}")
        
        # In-memory rate limiting
        now = time.time()
        if cache_key not in self._memory_cache:
            self._memory_cache[cache_key] = (1, now + window_seconds)
            return True
        count, expiry = self._memory_cache[cache_key]
        if expiry <= now:
            self._memory_cache[cache_key] = (1, now + window_seconds)
            return True
        if count >= limit:
            return False
        self._memory_cache[cache_key] = (count + 1, expiry)
        return True


cache = CacheManager()
