# backend/app/dependencies/auth.py
"""
Optional API key authentication dependency.

For development, the API key check is skipped.
In production, set API_KEY in .env to enforce it.
"""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException, status

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# If API_KEY is not set in config, auth is disabled
_API_KEY: Optional[str] = getattr(settings, "API_KEY", None) or None


async def verify_api_key(
    x_api_key: Annotated[Optional[str], Header(alias="X-API-Key")] = None,
) -> Optional[str]:
    """Verify the X-API-Key header if API_KEY is configured.

    Args:
        x_api_key: Optional API key from request header.

    Returns:
        The validated API key, or None if auth is disabled.

    Raises:
        HTTPException 401: If API_KEY is set and the header is wrong/missing.
    """
    if _API_KEY is None:
        return None  # Auth disabled in development

    if x_api_key != _API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )
    return x_api_key


# Type alias for use in route signatures
ApiKeyDep = Annotated[Optional[str], Depends(verify_api_key)]