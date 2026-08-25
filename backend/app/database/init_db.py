"""
Database initialisation helper.

Called once at application startup via the lifespan context manager
in main.py to ensure all tables exist before the first request.
"""

from __future__ import annotations

from app.database.session import engine
from app.models.base import Base
from app.models.generation import Generation  # noqa: F401 – registers with Base
from app.utils.logger import get_logger
from app.models.artifact import Artifact 

logger = get_logger(__name__)


async def init_db() -> None:
    """Create all database tables if they do not already exist.

    Uses SQLAlchemy's create_all() which is a no-op for tables
    that already exist, making it safe to call on every startup.

    Raises:
        SQLAlchemyError: If the database connection fails or the
            schema cannot be created.
    """
    logger.info("Initialising database schema …")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database schema ready ✓")


async def drop_db() -> None:
    """Drop all database tables.

    FOR TESTING AND DEVELOPMENT ONLY.
    Never call this in production.
    """
    logger.warning("Dropping all database tables!")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.warning("All tables dropped.")