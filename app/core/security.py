"""Security utilities for authentication and authorization."""

import hashlib
import secrets
from datetime import datetime
from typing import Optional

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_settings
from app.db import get_db
from app.models.database import APIKey

settings = get_settings()
security = HTTPBearer()


def generate_api_key() -> str:
    """
    Generate a new API key.

    Returns:
        A random API key with the configured prefix
    """
    random_part = secrets.token_urlsafe(32)
    return f"{settings.api_key_prefix}{random_part}"


def hash_api_key(api_key: str) -> str:
    """
    Hash an API key for storage.

    Args:
        api_key: The API key to hash

    Returns:
        SHA256 hash of the API key
    """
    return hashlib.sha256(api_key.encode()).hexdigest()


async def verify_api_key(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: AsyncSession = Depends(get_db),
) -> APIKey:
    """
    Verify API key and return associated API key record.

    Args:
        credentials: HTTP Authorization credentials
        db: Database session

    Returns:
        APIKey record if valid

    Raises:
        HTTPException: If API key is invalid or inactive
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "message": "Missing API key",
                    "type": "authentication_error",
                    "code": "missing_api_key",
                }
            },
        )

    api_key_value = credentials.credentials
    api_key_hash = hash_api_key(api_key_value)

    # Query database for API key
    stmt = select(APIKey).where(APIKey.key_hash == api_key_hash)
    result = await db.execute(stmt)
    api_key = result.scalar_one_or_none()

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "message": "Invalid API key",
                    "type": "authentication_error",
                    "code": "invalid_api_key",
                }
            },
        )

    # Check if API key is active
    if not api_key.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "message": "API key is inactive",
                    "type": "authentication_error",
                    "code": "inactive_api_key",
                }
            },
        )

    # Check if API key has expired
    if api_key.expires_at and api_key.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "message": "API key has expired",
                    "type": "authentication_error",
                    "code": "expired_api_key",
                }
            },
        )

    # Update last_used_at timestamp
    api_key.last_used_at = datetime.utcnow()
    await db.commit()

    return api_key


async def check_budget_limit(api_key: APIKey, estimated_cost: float = 0.0) -> None:
    """
    Check if API key has exceeded budget limit.

    Args:
        api_key: API key record
        estimated_cost: Estimated cost of the request

    Raises:
        HTTPException: If budget limit exceeded
    """
    if api_key.budget_limit is None:
        return

    projected_spend = api_key.current_spend + estimated_cost

    if projected_spend > api_key.budget_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": {
                    "message": f"Budget limit exceeded. Current: ${api_key.current_spend:.2f}, Limit: ${api_key.budget_limit:.2f}",
                    "type": "budget_error",
                    "code": "budget_limit_exceeded",
                }
            },
        )


def check_scopes(api_key: APIKey, required_scope: str) -> None:
    """
    Check if API key has required scope.

    Args:
        api_key: API key record
        required_scope: Required scope for the operation

    Raises:
        HTTPException: If scope is missing
    """
    if not api_key.scopes:
        return  # No scopes defined = full access

    scopes = api_key.scopes if isinstance(api_key.scopes, list) else []

    if required_scope not in scopes and "*" not in scopes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "message": f"Missing required scope: {required_scope}",
                    "type": "authorization_error",
                    "code": "insufficient_scope",
                }
            },
        )
