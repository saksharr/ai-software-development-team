"""
SQLAlchemy ORM model for generation runs.

Each row represents one POST /generate invocation and stores the
complete pipeline result so it can be retrieved later.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship          # ← THIS WAS MISSING

from app.models.base import Base


class Generation(Base):
    """ORM model representing a single generation run.

    Attributes:
        id: Auto-incremented surrogate primary key.
        generation_id: UUID string used in API URLs.
        project_name: Human-readable project name.
        problem_statement: Original user input.
        status: Pipeline lifecycle status.
        requirements_document: Full requirements Markdown.
        architecture_document: Full architecture Markdown.
        generated_code_document: JSON blob of all code files.
        test_document: JSON blob of all test files.
        documentation_document: JSON blob of all doc files.
        revision_history: JSON list of RevisionRecord dicts.
        all_bug_reports: JSON list of all BugReport dicts.
        storage_path: Root directory where artefacts were saved.
        total_elapsed_seconds: End-to-end pipeline time.
        revision_iterations: Number of developer revision loops.
        total_bugs_found: Total bugs across all iterations.
        error_message: Error description on failure.
        created_at: Row creation timestamp (UTC).
        completed_at: Pipeline completion timestamp (UTC).
        artifacts: Relationship to Artifact rows for this generation.
    """

    __tablename__ = "generations"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    generation_id: str = Column(
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
        index=True,
    )
    project_name: str = Column(String(120), nullable=False)
    problem_statement: str = Column(Text, nullable=False)
    status: str = Column(
        String(30),
        nullable=False,
        default="pending",
    )

    # Agent output blobs
    requirements_document: str   = Column(Text, nullable=True)
    architecture_document: str   = Column(Text, nullable=True)
    generated_code_document: str = Column(Text, nullable=True)
    test_document: str           = Column(Text, nullable=True)
    documentation_document: str  = Column(Text, nullable=True)

    # Revision tracking
    revision_history: list = Column(JSON, nullable=False, default=list)
    all_bug_reports: list  = Column(JSON, nullable=False, default=list)

    # Storage
    storage_path: str = Column(String(512), nullable=True)

    # Metrics
    total_elapsed_seconds: float = Column(Float,   nullable=False, default=0.0)
    revision_iterations: int     = Column(Integer, nullable=False, default=0)
    total_bugs_found: int        = Column(Integer, nullable=False, default=0)

    # Error info
    error_message: str = Column(Text, nullable=True)

    # Timestamps
    created_at: datetime = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    completed_at: datetime = Column(DateTime(timezone=True), nullable=True)

    # Relationship to artifacts
    artifacts = relationship(
        "Artifact",
        back_populates="generation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        """Return concise string representation.

        Returns:
            String with generation_id and status.
        """
        return (
            f"<Generation id={self.generation_id!r} "
            f"status={self.status!r} "
            f"project={self.project_name!r}>"
        )

    def to_dict(self) -> dict:
        """Serialise the model to a plain dictionary.

        Returns:
            Dict with all column values. DateTime fields are
            converted to ISO-8601 strings.
        """
        return {
            "id":                      self.id,
            "generation_id":           self.generation_id,
            "project_name":            self.project_name,
            "problem_statement":       self.problem_statement,
            "status":                  self.status,
            "requirements_document":   self.requirements_document,
            "architecture_document":   self.architecture_document,
            "generated_code_document": self.generated_code_document,
            "test_document":           self.test_document,
            "documentation_document":  self.documentation_document,
            "revision_history":        self.revision_history or [],
            "all_bug_reports":         self.all_bug_reports or [],
            "storage_path":            self.storage_path,
            "total_elapsed_seconds":   self.total_elapsed_seconds,
            "revision_iterations":     self.revision_iterations,
            "total_bugs_found":        self.total_bugs_found,
            "error_message":           self.error_message,
            "created_at":   self.created_at.isoformat()   if self.created_at   else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }