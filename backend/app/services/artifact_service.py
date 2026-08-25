"""
Artifact service — DB queries and file serving for artifacts.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, status
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.artifact import Artifact
from app.utils.logger import get_logger

logger = get_logger(__name__)


def human_readable_size(size_bytes: int) -> str:
    """Convert bytes to a human-readable string.

    Args:
        size_bytes: File size in bytes.

    Returns:
        Human-readable string like '1.2 MB'.
    """
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes //= 1024
    return f"{size_bytes:.1f} TB"


class ArtifactService:
    """Database and file operations for Artifact records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_artifacts(self, project_id: str) -> list[Artifact]:
        """Return all artifacts for a project.

        Args:
            project_id: Project UUID.

        Returns:
            List of Artifact ORM objects.

        Raises:
            HTTPException 404: If no artifacts found.
        """
        result = await self.db.execute(
            select(Artifact)
            .where(Artifact.project_id == project_id)
            .order_by(Artifact.created_at)
        )
        artifacts = list(result.scalars().all())

        if not artifacts:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No artifacts found for project '{project_id}'.",
            )
        return artifacts

    async def get_artifact(self, artifact_id: str) -> Artifact:
        """Return a single artifact by its UUID.

        Args:
            artifact_id: Artifact UUID.

        Returns:
            Artifact ORM object.

        Raises:
            HTTPException 404: If not found.
        """
        result = await self.db.execute(
            select(Artifact).where(Artifact.artifact_id == artifact_id)
        )
        artifact = result.scalar_one_or_none()
        if artifact is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artifact '{artifact_id}' not found.",
            )
        return artifact

    async def get_artifact_by_type(
        self,
        project_id:    str,
        artifact_type: str,
    ) -> Artifact:
        """Return a specific artifact type for a project.

        Args:
            project_id:    Project UUID.
            artifact_type: One of requirements|architecture|code|tests|readme.

        Returns:
            Artifact ORM object.

        Raises:
            HTTPException 404: If not found.
        """
        valid_types = {"requirements", "architecture", "code", "tests", "readme"}
        if artifact_type not in valid_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Invalid artifact type '{artifact_type}'. "
                    f"Valid types: {sorted(valid_types)}"
                ),
            )

        result = await self.db.execute(
            select(Artifact).where(
                Artifact.project_id   == project_id,
                Artifact.artifact_type == artifact_type,
            )
        )
        artifact = result.scalar_one_or_none()
        if artifact is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Artifact type '{artifact_type}' not found "
                    f"for project '{project_id}'."
                ),
            )
        return artifact

    def download_file_response(
        self,
        artifact: Artifact,
        inline:   bool = False,
    ) -> FileResponse:
        """Build a FileResponse for an artifact file.

        Args:
            artifact: Artifact ORM object.
            inline:   If True, use inline disposition (browser preview).
                      If False, use attachment (force download).

        Returns:
            FastAPI FileResponse.

        Raises:
            HTTPException 404: If the file doesn't exist on disk.
        """
        file_path = Path(artifact.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Artifact file missing from storage: "
                    f"{artifact.file_name}"
                ),
            )

        disposition = "inline" if inline else "attachment"
        return FileResponse(
            path             = str(file_path),
            media_type       = artifact.content_type,
            filename         = artifact.file_name,
            headers          = {
                "Content-Disposition": (
                    f'{disposition}; filename="{artifact.file_name}"'
                )
            },
        )

    def read_file_content(self, artifact: Artifact) -> bytes:
        """Read artifact file content from disk.

        Args:
            artifact: Artifact ORM object.

        Returns:
            Raw file bytes.

        Raises:
            HTTPException 404: If file missing from disk.
        """
        file_path = Path(artifact.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artifact file missing: {artifact.file_name}",
            )
        return file_path.read_bytes()