"""Usage tracking and cost calculation service."""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import APIKey, Request, UsageQuota


class UsageTracker:
    """Track usage and calculate costs for LLM requests."""

    # Cost per 1K tokens (update these with actual pricing)
    COSTS = {
        # OpenAI
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        # Anthropic
        "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
        "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
        "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
        # Add more models as needed
    }

    @staticmethod
    def calculate_cost(
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """
        Calculate cost for a request.

        Args:
            model: Model name
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens

        Returns:
            Total cost in USD
        """
        # Get model pricing
        model_costs = UsageTracker.COSTS.get(model, {"input": 0.0, "output": 0.0})

        # Calculate cost (pricing is per 1K tokens)
        input_cost = (prompt_tokens / 1000) * model_costs["input"]
        output_cost = (completion_tokens / 1000) * model_costs["output"]

        return round(input_cost + output_cost, 6)

    @staticmethod
    async def track_request(
        db: AsyncSession,
        api_key_id: UUID,
        user_id: Optional[UUID],
        team_id: Optional[UUID],
        endpoint: str,
        method: str,
        model: str,
        provider: Optional[str],
        prompt_tokens: int,
        completion_tokens: int,
        status_code: int,
        latency_ms: Optional[float] = None,
        error_message: Optional[str] = None,
        request_metadata: Optional[dict[str, Any]] = None,
    ) -> Request:
        """
        Track a request in the database.

        Args:
            db: Database session
            api_key_id: API key ID
            user_id: User ID (optional)
            team_id: Team ID (optional)
            endpoint: API endpoint
            method: HTTP method
            model: Model used
            provider: LLM provider
            prompt_tokens: Input tokens
            completion_tokens: Output tokens
            status_code: HTTP status code
            latency_ms: Request latency in milliseconds
            error_message: Error message if failed
            request_metadata: Additional metadata

        Returns:
            Created request record
        """
        total_tokens = prompt_tokens + completion_tokens
        cost = UsageTracker.calculate_cost(model, prompt_tokens, completion_tokens)

        # Create request record
        request = Request(
            api_key_id=api_key_id,
            user_id=user_id,
            team_id=team_id,
            endpoint=endpoint,
            method=method,
            model=model,
            provider=provider,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost=cost,
            latency_ms=latency_ms,
            status_code=status_code,
            error_message=error_message,
            request_metadata=request_metadata,
        )

        db.add(request)
        await db.flush()

        # Update usage quota
        await UsageTracker.update_quota(
            db=db,
            api_key_id=api_key_id,
            tokens=total_tokens,
            cost=cost,
        )

        # Update API key spend
        stmt = select(APIKey).where(APIKey.id == api_key_id)
        result = await db.execute(stmt)
        api_key = result.scalar_one_or_none()

        if api_key:
            api_key.current_spend += cost

        await db.commit()

        return request

    @staticmethod
    async def update_quota(
        db: AsyncSession,
        api_key_id: UUID,
        tokens: int,
        cost: float,
    ) -> UsageQuota:
        """
        Update usage quota for API key.

        Args:
            db: Database session
            api_key_id: API key ID
            tokens: Tokens used
            cost: Cost incurred

        Returns:
            Updated usage quota record
        """
        # Get or create usage quota
        stmt = select(UsageQuota).where(UsageQuota.api_key_id == api_key_id)
        result = await db.execute(stmt)
        quota = result.scalar_one_or_none()

        now = datetime.utcnow()

        if not quota:
            # Create new quota
            quota = UsageQuota(
                api_key_id=api_key_id,
                monthly_requests=1,
                monthly_tokens=tokens,
                monthly_cost=cost,
                last_reset_at=now,
            )
            db.add(quota)
        else:
            # Check if we need to reset (new month)
            if quota.last_reset_at.month != now.month or quota.last_reset_at.year != now.year:
                quota.monthly_requests = 1
                quota.monthly_tokens = tokens
                quota.monthly_cost = cost
                quota.last_reset_at = now
            else:
                # Update existing quota
                quota.monthly_requests += 1
                quota.monthly_tokens += tokens
                quota.monthly_cost += cost

        await db.flush()
        return quota

    @staticmethod
    async def get_usage_stats(
        db: AsyncSession,
        api_key_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> dict[str, Any]:
        """
        Get usage statistics for an API key.

        Args:
            db: Database session
            api_key_id: API key ID
            start_date: Start date for stats (optional)
            end_date: End date for stats (optional)

        Returns:
            Dictionary with usage statistics
        """
        from sqlalchemy import func

        # Build query
        stmt = select(
            func.count(Request.id).label("total_requests"),
            func.sum(Request.total_tokens).label("total_tokens"),
            func.sum(Request.cost).label("total_cost"),
            func.avg(Request.latency_ms).label("avg_latency"),
        ).where(Request.api_key_id == api_key_id)

        if start_date:
            stmt = stmt.where(Request.created_at >= start_date)
        if end_date:
            stmt = stmt.where(Request.created_at <= end_date)

        result = await db.execute(stmt)
        stats = result.first()

        return {
            "total_requests": stats.total_requests or 0,
            "total_tokens": stats.total_tokens or 0,
            "total_cost": float(stats.total_cost or 0.0),
            "avg_latency_ms": float(stats.avg_latency or 0.0),
        }


# Global usage tracker instance
usage_tracker = UsageTracker()
