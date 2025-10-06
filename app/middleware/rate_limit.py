"""Redis-based rate limiting middleware."""

import time
from typing import Optional

import redis.asyncio as redis
from fastapi import HTTPException, status

from app.core import get_settings
from app.models.database import APIKey

settings = get_settings()

# Redis client (will be initialized in lifespan)
redis_client: Optional[redis.Redis] = None


async def init_redis() -> redis.Redis:
    """Initialize Redis connection."""
    global redis_client
    redis_client = redis.from_url(
        str(settings.redis_url),
        encoding="utf-8",
        decode_responses=True,
        max_connections=settings.redis_max_connections,
    )
    return redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()


class RateLimiter:
    """Token-aware rate limiter using Redis sliding window."""

    def __init__(self, redis_client: redis.Redis):
        """Initialize rate limiter with Redis client."""
        self.redis = redis_client

    async def check_rate_limit(
        self,
        api_key: APIKey,
        tokens: int = 1,
    ) -> None:
        """
        Check rate limits for API key.

        Uses sliding window algorithm with Redis sorted sets.

        Args:
            api_key: API key record with rate limit configuration
            tokens: Number of tokens for this request

        Raises:
            HTTPException: If rate limit exceeded
        """
        if not settings.rate_limit_enabled:
            return

        now = time.time()
        window = 60  # 1 minute window

        # Get rate limits from API key or use defaults
        rpm_limit = api_key.rate_limit_rpm or settings.default_rate_limit_rpm
        tpm_limit = api_key.rate_limit_tpm or settings.default_rate_limit_tpm

        # Check RPM (Requests Per Minute)
        rpm_key = f"ratelimit:rpm:{api_key.id}"
        await self._check_limit(
            key=rpm_key,
            limit=rpm_limit,
            window=window,
            increment=1,
            now=now,
            limit_type="requests per minute",
        )

        # Check TPM (Tokens Per Minute)
        tpm_key = f"ratelimit:tpm:{api_key.id}"
        await self._check_limit(
            key=tpm_key,
            limit=tpm_limit,
            window=window,
            increment=tokens,
            now=now,
            limit_type="tokens per minute",
        )

    async def _check_limit(
        self,
        key: str,
        limit: int,
        window: int,
        increment: int,
        now: float,
        limit_type: str,
    ) -> None:
        """
        Check individual rate limit using sliding window.

        Args:
            key: Redis key for this limit
            limit: Maximum allowed in window
            window: Time window in seconds
            increment: Amount to increment (1 for requests, N for tokens)
            now: Current timestamp
            limit_type: Description of limit type for error message

        Raises:
            HTTPException: If limit exceeded
        """
        pipe = self.redis.pipeline()

        # Remove old entries outside the window
        window_start = now - window
        pipe.zremrangebyscore(key, "-inf", window_start)

        # Count current usage in window
        pipe.zcard(key)

        # Execute pipeline
        results = await pipe.execute()
        current_usage = results[1]

        # Check if limit would be exceeded
        if current_usage + increment > limit:
            # Calculate retry-after in seconds
            oldest_in_window = await self.redis.zrange(key, 0, 0, withscores=True)
            retry_after = (
                int(window - (now - oldest_in_window[0][1])) if oldest_in_window else window
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": {
                        "message": f"Rate limit exceeded: {limit} {limit_type}",
                        "type": "rate_limit_error",
                        "code": "rate_limit_exceeded",
                    }
                },
                headers={"Retry-After": str(retry_after)},
            )

        # Add current request/tokens to window
        await self.redis.zadd(key, {f"{now}:{increment}": now})

        # Set expiry on key
        await self.redis.expire(key, window * 2)

    async def get_usage(self, api_key: APIKey) -> dict[str, int]:
        """
        Get current rate limit usage for API key.

        Args:
            api_key: API key record

        Returns:
            Dictionary with current RPM and TPM usage
        """
        now = time.time()
        window = 60
        window_start = now - window

        rpm_key = f"ratelimit:rpm:{api_key.id}"
        tpm_key = f"ratelimit:tpm:{api_key.id}"

        # Count requests in current window
        rpm_count = await self.redis.zcount(rpm_key, window_start, now)

        # Sum tokens in current window
        tpm_entries = await self.redis.zrangebyscore(
            tpm_key, window_start, now, withscores=True
        )
        tpm_count = sum(int(entry[0].split(":")[1]) for entry in tpm_entries)

        return {
            "requests_per_minute": rpm_count,
            "tokens_per_minute": tpm_count,
            "rpm_limit": api_key.rate_limit_rpm or settings.default_rate_limit_rpm,
            "tpm_limit": api_key.rate_limit_tpm or settings.default_rate_limit_tpm,
        }


# Global rate limiter instance
rate_limiter: Optional[RateLimiter] = None


async def get_rate_limiter() -> RateLimiter:
    """Get rate limiter instance."""
    global rate_limiter
    if rate_limiter is None:
        if redis_client is None:
            await init_redis()
        rate_limiter = RateLimiter(redis_client)
    return rate_limiter
