"""
Health check routes.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.config import settings

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Health check")
async def health() -> dict:
    """Return service health status.

    Returns:
        Dict with status, version, and active LLM provider.
    """
    return {
        "status":       "ok",
        "service":      settings.APP_NAME,
        "version":      settings.APP_VERSION,
        "environment":  settings.APP_ENV,
        "llm_provider": settings.LLM_PROVIDER,
        "active_model": settings.active_model,
    }