"""
Aggregate API router.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes.generate_routes import router as generate_router
from app.api.routes.artifact_routes import router as artifact_router
from app.api.routes.health_routes   import router as health_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(generate_router)
api_router.include_router(artifact_router)