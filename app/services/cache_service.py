"""Response caching service using Redis."""

import hashlib
import json
from typing import Any, Optional

import redis.asyncio as redis

from app.core import get_settings

settings = get_settings()


class CacheService:
    """Redis-based caching service for LLM responses."""

    def __init__(self, redis_client: redis.Redis):
        """Initialize cache service with Redis client."""
        self.redis = redis_client
        self.ttl = settings.cache_ttl_seconds
        self.enabled = settings.enable_caching

    def _generate_cache_key(
        self,
        model: str,
        messages: list[dict],
        **kwargs: Any,
    ) -> str:
        """
        Generate a cache key from request parameters.

        Args:
            model: Model name
            messages: Chat messages
            **kwargs: Additional parameters

        Returns:
            Cache key hash
        """
        # Create deterministic string from request params
        cache_data = {
            "model": model,
            "messages": messages,
            **kwargs,
        }

        # Sort dict for consistent hashing
        cache_str = json.dumps(cache_data, sort_keys=True)

        # Generate SHA256 hash
        cache_hash = hashlib.sha256(cache_str.encode()).hexdigest()

        return f"llm_cache:{model}:{cache_hash}"

    async def get(
        self,
        model: str,
        messages: list[dict],
        **kwargs: Any,
    ) -> Optional[dict[str, Any]]:
        """
        Get cached response.

        Args:
            model: Model name
            messages: Chat messages
            **kwargs: Additional parameters

        Returns:
            Cached response or None if not found
        """
        if not self.enabled:
            return None

        try:
            cache_key = self._generate_cache_key(model, messages, **kwargs)
            cached = await self.redis.get(cache_key)

            if cached:
                return json.loads(cached)

            return None

        except Exception as e:
            print(f"Cache get error: {str(e)}")
            return None

    async def set(
        self,
        model: str,
        messages: list[dict],
        response: dict[str, Any],
        **kwargs: Any,
    ) -> bool:
        """
        Cache a response.

        Args:
            model: Model name
            messages: Chat messages
            response: LLM response to cache
            **kwargs: Additional parameters

        Returns:
            True if cached successfully, False otherwise
        """
        if not self.enabled:
            return False

        try:
            cache_key = self._generate_cache_key(model, messages, **kwargs)
            response_json = json.dumps(response)

            await self.redis.setex(
                cache_key,
                self.ttl,
                response_json,
            )

            return True

        except Exception as e:
            print(f"Cache set error: {str(e)}")
            return False

    async def invalidate(self, model: str) -> int:
        """
        Invalidate all cache entries for a model.

        Args:
            model: Model name

        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0

        try:
            pattern = f"llm_cache:{model}:*"
            keys = []

            async for key in self.redis.scan_iter(match=pattern):
                keys.append(key)

            if keys:
                return await self.redis.delete(*keys)

            return 0

        except Exception as e:
            print(f"Cache invalidate error: {str(e)}")
            return 0

    async def get_stats(self) -> dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        try:
            info = await self.redis.info("stats")
            keyspace = await self.redis.info("keyspace")

            # Count cache keys
            cache_keys = 0
            async for _ in self.redis.scan_iter(match="llm_cache:*"):
                cache_keys += 1

            return {
                "enabled": self.enabled,
                "ttl_seconds": self.ttl,
                "cache_keys": cache_keys,
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "hit_rate": (
                    info.get("keyspace_hits", 0) /
                    (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
                    if info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0) > 0
                    else 0.0
                ),
            }

        except Exception as e:
            print(f"Cache stats error: {str(e)}")
            return {"enabled": self.enabled, "error": str(e)}


# Global cache service instance (initialized in lifespan)
cache_service: Optional[CacheService] = None


async def get_cache_service() -> Optional[CacheService]:
    """Get cache service instance."""
    return cache_service
