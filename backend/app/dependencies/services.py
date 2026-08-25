# backend/app/dependencies/services.py
"""
Service dependency factories for FastAPI Depends() injection.
"""

from __future__ import annotations

from typing import Annotated, AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.services.artifact_service import ArtifactService


async def get_artifact_service(
    db: AsyncSession = Depends(get_db),
) -> AsyncGenerator[ArtifactService, None]:
    """Provide an ArtifactService with an injected DB session.

    Args:
        db: Async database session from get_db dependency.

    Yields:
        ArtifactService instance.
    """
    yield ArtifactService(db)


# Type alias for route signatures
ArtifactServiceDep = Annotated[ArtifactService, Depends(get_artifact_service)]