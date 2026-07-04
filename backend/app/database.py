"""
asyncpg connection pool management.

Provides a global connection pool that is initialized on app startup
and closed on app shutdown via FastAPI lifespan events.
"""

import asyncpg
from app.config import get_settings

# Global connection pool — initialized during app lifespan
_pool: asyncpg.Pool | None = None


async def init_pool() -> asyncpg.Pool:
    """Create and return the asyncpg connection pool."""
    global _pool
    settings = get_settings()

    _pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=settings.db_min_pool_size,
        max_size=settings.db_max_pool_size,
        server_settings={'statement_timeout': '10000'},
        statement_cache_size=0,
    )
    return _pool


async def close_pool() -> None:
    """Close the global connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    """
    Retrieve the active connection pool.

    Raises RuntimeError if the pool has not been initialized yet.
    """
    if _pool is None:
        raise RuntimeError(
            "Database pool is not initialized. "
            "Ensure the application lifespan has started."
        )
    return _pool
