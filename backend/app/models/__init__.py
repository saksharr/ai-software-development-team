"""
ORM models package.

Import all models here so SQLAlchemy's Base.metadata
registers them before create_all() is called.
"""

from app.models.base import Base
from app.models.generation import Generation
from app.models.artifact import Artifact

__all__ = ["Base", "Generation", "Artifact"]