"""
SQLAlchemy ORM model for pipeline artifacts.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import Base


class Artifact(Base):
    """Single artifact file produced by the pipeline."""

    __tablename__ = "artifacts"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    artifact_id: str = Column(
        String(36), unique=True, nullable=False,
        default=lambda: str(uuid.uuid4()), index=True,
    )

    generation_id: int = Column(
        Integer,
        ForeignKey("generations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    project_id:   str = Column(String(36),  nullable=False, index=True)
    artifact_type: str = Column(String(50),  nullable=False)
    file_name:    str = Column(String(255), nullable=False)
    display_name: str = Column(String(255), nullable=False)
    content_type: str = Column(String(100), nullable=False, default="text/plain")
    file_size_bytes: int = Column(Integer,  nullable=False, default=0)
    description:  str = Column(Text,        nullable=True)
    file_path:    str = Column(String(512), nullable=False)   # ← THIS was missing from old DB

    created_at: datetime = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    generation = relationship("Generation", back_populates="artifacts")

    def __repr__(self) -> str:
        return (
            f"<Artifact id={self.artifact_id!r} "
            f"type={self.artifact_type!r}>"
        )

    def to_dict(self) -> dict:
        return {
            "artifact_id":     self.artifact_id,
            "generation_id":   self.generation_id,
            "project_id":      self.project_id,
            "artifact_type":   self.artifact_type,
            "file_name":       self.file_name,
            "display_name":    self.display_name,
            "content_type":    self.content_type,
            "file_size_bytes": self.file_size_bytes,
            "description":     self.description,
            "file_path":       self.file_path,
            "created_at":      self.created_at.isoformat() if self.created_at else None,
        }