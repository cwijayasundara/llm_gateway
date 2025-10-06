#!/usr/bin/env python3
"""Script to create an admin API key."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core import get_settings
from app.core.security import generate_api_key, hash_api_key
from app.models.database import APIKey

settings = get_settings()


async def create_admin_key():
    """Create an admin API key."""
    # Create async engine
    engine = create_async_engine(str(settings.database_url))

    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        # Generate admin key
        api_key = generate_api_key()
        key_hash = hash_api_key(api_key)

        # Create admin API key
        admin_key = APIKey(
            key_hash=key_hash,
            name="Admin Key (Bootstrap)",
            scopes=["admin", "*"],
            rate_limit_rpm=1000,
            rate_limit_tpm=1000000,
        )

        session.add(admin_key)
        await session.commit()

        print("=" * 60)
        print("Admin API Key Created Successfully!")
        print("=" * 60)
        print(f"\nAPI Key: {api_key}")
        print(f"Key ID: {admin_key.id}")
        print(f"Scopes: {admin_key.scopes}")
        print("\n⚠️  IMPORTANT: Save this key securely. It won't be shown again!")
        print("=" * 60)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_admin_key())
