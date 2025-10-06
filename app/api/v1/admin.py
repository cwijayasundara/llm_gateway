"""Admin endpoints for API key management."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import check_scopes, generate_api_key, hash_api_key, verify_api_key
from app.db import get_db
from app.models.database import APIKey, User
from app.models.requests import CreateAPIKeyRequest
from app.models.responses import APIKeyResponse, UsageStats
from app.services.usage_tracker import usage_tracker

router = APIRouter()


@router.post(
    "/keys",
    response_model=APIKeyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create API Key",
    description="""
    Create a new API key with configurable rate limits and permissions.

    **Requires**: Admin scope

    **Features**:
    - Set custom rate limits (RPM/TPM)
    - Configure monthly budget limits
    - Set expiration dates
    - Define scopes/permissions

    **Example Request**:
    ```json
    {
      "name": "Production API Key",
      "rate_limit_rpm": 100,
      "rate_limit_tpm": 200000,
      "budget_limit": 1000.00,
      "expires_at": "2025-12-31T23:59:59Z",
      "scopes": ["chat", "embeddings"]
    }
    ```

    **Important**: The actual API key is only returned once during creation. Store it securely!
    """,
    tags=["Admin - API Keys"],
)
async def create_api_key(
    request: CreateAPIKeyRequest,
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new API key.

    Requires admin scope.
    """
    # Check if caller has admin scope
    check_scopes(api_key, "admin")

    # Generate new API key
    new_api_key = generate_api_key()
    key_hash = hash_api_key(new_api_key)

    # Parse expiration date if provided
    expires_at = None
    if request.expires_at:
        try:
            expires_at = datetime.fromisoformat(request.expires_at.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"message": "Invalid date format for expires_at"}},
            )

    # Create API key record
    new_key = APIKey(
        key_hash=key_hash,
        name=request.name,
        team_id=request.team_id,
        rate_limit_rpm=request.rate_limit_rpm,
        rate_limit_tpm=request.rate_limit_tpm,
        budget_limit=request.budget_limit,
        expires_at=expires_at,
        scopes=request.scopes,
    )

    db.add(new_key)
    await db.commit()
    await db.refresh(new_key)

    return APIKeyResponse(
        id=str(new_key.id),
        key=new_api_key,  # Only returned on creation
        name=new_key.name,
        team_id=str(new_key.team_id) if new_key.team_id else None,
        rate_limit_rpm=new_key.rate_limit_rpm,
        rate_limit_tpm=new_key.rate_limit_tpm,
        budget_limit=new_key.budget_limit,
        created_at=new_key.created_at.isoformat(),
        expires_at=new_key.expires_at.isoformat() if new_key.expires_at else None,
        scopes=new_key.scopes,
    )


@router.get("/keys", response_model=list[dict])
async def list_api_keys(
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
):
    """
    List API keys.

    Requires admin scope.
    """
    check_scopes(api_key, "admin")

    stmt = select(APIKey).limit(limit).offset(offset).order_by(APIKey.created_at.desc())
    result = await db.execute(stmt)
    keys = result.scalars().all()

    return [
        {
            "id": str(key.id),
            "name": key.name,
            "team_id": str(key.team_id) if key.team_id else None,
            "is_active": key.is_active,
            "rate_limit_rpm": key.rate_limit_rpm,
            "rate_limit_tpm": key.rate_limit_tpm,
            "budget_limit": key.budget_limit,
            "current_spend": key.current_spend,
            "created_at": key.created_at.isoformat(),
            "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
            "expires_at": key.expires_at.isoformat() if key.expires_at else None,
        }
        for key in keys
    ]


@router.delete("/keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
):
    """
    Revoke (deactivate) an API key.

    Requires admin scope.
    """
    check_scopes(api_key, "admin")

    stmt = select(APIKey).where(APIKey.id == key_id)
    result = await db.execute(stmt)
    key_to_revoke = result.scalar_one_or_none()

    if not key_to_revoke:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"message": "API key not found"}},
        )

    key_to_revoke.is_active = False
    await db.commit()


@router.get(
    "/usage",
    response_model=UsageStats,
    summary="Get Usage Statistics",
    description="""
    Retrieve usage statistics for API keys including tokens, costs, and request counts.

    **Features**:
    - Total requests and tokens used
    - Total cost in USD
    - Filter by date range
    - View your own stats or any key's stats (admin only)

    **Query Parameters**:
    - `start_date`: Filter from this date (ISO 8601 format)
    - `end_date`: Filter to this date (ISO 8601 format)
    - `key_id`: Get stats for specific key (requires admin scope)

    **Example**:
    ```
    GET /v1/admin/usage?start_date=2025-10-01T00:00:00Z&end_date=2025-10-06T23:59:59Z
    ```

    **Response**:
    ```json
    {
      "total_requests": 1234,
      "total_tokens": 567890,
      "total_cost": 45.67,
      "period_start": "2025-10-01T00:00:00Z",
      "period_end": "2025-10-06T23:59:59Z"
    }
    ```
    """,
    tags=["Admin - Usage"],
)
async def get_usage_stats(
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
    start_date: Optional[str] = Query(default=None, description="Start date (ISO 8601)"),
    end_date: Optional[str] = Query(default=None, description="End date (ISO 8601)"),
    key_id: Optional[str] = Query(default=None, description="API key ID (admin only)"),
):
    """
    Get usage statistics.

    If key_id is provided (requires admin scope), get stats for that key.
    Otherwise, get stats for the caller's key.
    """
    # Determine which key to get stats for
    target_key_id = api_key.id

    if key_id:
        check_scopes(api_key, "admin")
        target_key_id = key_id

    # Parse dates
    start_dt = None
    end_dt = None

    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"message": "Invalid start_date format"}},
            )

    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"message": "Invalid end_date format"}},
            )

    # Get usage stats
    stats = await usage_tracker.get_usage_stats(
        db=db,
        api_key_id=target_key_id,
        start_date=start_dt,
        end_date=end_dt,
    )

    return UsageStats(
        total_requests=stats["total_requests"],
        total_tokens=stats["total_tokens"],
        total_cost=stats["total_cost"],
        period_start=start_date or "",
        period_end=end_date or "",
    )


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    email: str,
    name: Optional[str] = None,
    api_key: APIKey = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new user.

    Requires admin scope.
    """
    check_scopes(api_key, "admin")

    # Check if user already exists
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"message": "User with this email already exists"}},
        )

    # Create user
    new_user = User(email=email, name=name)
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return {
        "id": str(new_user.id),
        "email": new_user.email,
        "name": new_user.name,
        "is_active": new_user.is_active,
        "created_at": new_user.created_at.isoformat(),
    }
