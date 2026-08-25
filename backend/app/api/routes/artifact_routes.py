"""
Artifact API Routes
====================
GET /artifacts/{project_id}                – list all artifacts for a project
GET /artifacts/{project_id}/{artifact_type} – download by project + type
GET /artifacts/by-id/{artifact_id}         – download by artifact UUID
GET /artifacts/by-id/{artifact_id}/preview – preview inline
GET /artifacts/{project_id}/download-all   – download all as ZIP
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path as FPath, status
from fastapi.responses import FileResponse, Response, StreamingResponse

from app.api.schemas.artifact_schemas import ArtifactListResponse, ArtifactSchema
from app.api.schemas.common_schemas import APIResponse
from app.dependencies.auth import ApiKeyDep
from app.dependencies.services import ArtifactServiceDep
from app.services.artifact_service import human_readable_size
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix   = "/artifacts",
    tags     = ["Artifacts"],
)


# NOTE: Fixed route order — specific paths BEFORE parameterised paths
# /by-id/{id}  MUST come before /{project_id} to avoid shadowing


@router.get(
    "/by-id/{artifact_id}",
    summary        = "Download artifact by UUID",
    response_class = FileResponse,
)
async def download_artifact_by_id(
    artifact_id: Annotated[str, FPath(description="Artifact UUID")],
    service:     ArtifactServiceDep,
    api_key:     ApiKeyDep,
) -> Response:
    """Download an artifact by its UUID.

    Args:
        artifact_id: Artifact UUID from list response.
        service:     Injected ArtifactService.
        api_key:     Optional API key.

    Returns:
        FileResponse as attachment download, or inline Response if file missing.
    """
    artifact = await service.get_artifact(artifact_id)
    return _serve_artifact(artifact, inline=False)


@router.get(
    "/by-id/{artifact_id}/preview",
    summary = "Preview artifact inline",
)
async def preview_artifact(
    artifact_id: Annotated[str, FPath(description="Artifact UUID")],
    service:     ArtifactServiceDep,
    api_key:     ApiKeyDep,
) -> Response:
    """Return artifact content inline for browser preview.

    Args:
        artifact_id: Artifact UUID.
        service:     Injected ArtifactService.
        api_key:     Optional API key.

    Returns:
        Response with inline Content-Disposition.
    """
    artifact = await service.get_artifact(artifact_id)
    return _serve_artifact(artifact, inline=True)


@router.get(
    "/{project_id}",
    response_model = APIResponse[ArtifactListResponse],
    summary        = "List all artifacts for a project",
)
async def list_artifacts(
    project_id: Annotated[str, FPath(description="Generation / project UUID")],
    service:    ArtifactServiceDep,
    api_key:    ApiKeyDep,
) -> APIResponse[ArtifactListResponse]:
    """List all artifacts for a project.

    Args:
        project_id: Project UUID.
        service:    Injected ArtifactService.
        api_key:    Optional API key.

    Returns:
        APIResponse wrapping ArtifactListResponse.
    """
    artifacts = await service.list_artifacts(project_id)
    total_size = sum(a.file_size_bytes for a in artifacts)

    schemas = [
        ArtifactSchema(
            artifact_id      = a.artifact_id,
            project_id       = a.project_id,
            artifact_type    = a.artifact_type,
            file_name        = a.file_name,
            display_name     = a.display_name,
            content_type     = a.content_type,
            file_size_bytes  = a.file_size_bytes,
            file_size_human  = human_readable_size(a.file_size_bytes),
            description      = a.description or "",
            download_url     = (
                f"{settings.API_PREFIX}/artifacts/by-id/{a.artifact_id}"
            ),
            created_at       = a.created_at,
        )
        for a in artifacts
    ]

    return APIResponse(
        message = f"Found {len(schemas)} artifact(s).",
        data    = ArtifactListResponse(
            project_id       = project_id,
            total_count      = len(schemas),
            total_size_bytes = total_size,
            artifacts        = schemas,
        ),
    )


@router.get(
    "/{project_id}/download-all",
    summary = "Download all artifacts as a ZIP archive",
)
async def download_all_artifacts(
    project_id: Annotated[str, FPath(description="Project UUID")],
    service:    ArtifactServiceDep,
    api_key:    ApiKeyDep,
) -> StreamingResponse:
    """Bundle all artifacts for a project into a ZIP and stream it.

    Args:
        project_id: Project UUID.
        service:    Injected ArtifactService.
        api_key:    Optional API key.

    Returns:
        StreamingResponse with application/zip content.
    """
    artifacts = await service.list_artifacts(project_id)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for artifact in artifacts:
            file_path = Path(artifact.file_path)
            if file_path.exists():
                zf.write(file_path, arcname=artifact.file_name)
            else:
                # Write a placeholder if file is missing from disk
                zf.writestr(
                    artifact.file_name,
                    f"# {artifact.display_name}\n# File missing from storage.\n",
                )

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type = "application/zip",
        headers    = {
            "Content-Disposition": f'attachment; filename="{project_id}_artifacts.zip"',
        },
    )


@router.get(
    "/{project_id}/{artifact_type}",
    summary        = "Download artifact by project and type",
)
async def download_artifact_by_type(
    project_id:    Annotated[str, FPath(description="Project UUID")],
    artifact_type: Annotated[str, FPath(description="Artifact type key")],
    service:       ArtifactServiceDep,
    api_key:       ApiKeyDep,
) -> Response:
    """Download a specific artifact type for a project.

    Args:
        project_id:    Project UUID.
        artifact_type: requirements | architecture | code | tests | readme
        service:       Injected ArtifactService.
        api_key:       Optional API key.

    Returns:
        FileResponse as attachment download.
    """
    artifact = await service.get_artifact_by_type(project_id, artifact_type)
    return _serve_artifact(artifact, inline=False)


# ── Internal helper ───────────────────────────────────────────────────────────

def _serve_artifact(artifact, *, inline: bool) -> Response:
    """Serve an artifact either as a download attachment or inline preview.

    Falls back to reading file bytes directly if FileResponse fails,
    which prevents 500 errors when the file path is valid but FastAPI's
    static file serving has issues.

    Args:
        artifact: Artifact ORM instance.
        inline:   True for browser preview, False for forced download.

    Returns:
        Response with correct headers for download or preview.

    Raises:
        HTTPException 404: If the file does not exist on disk.
    """
    file_path = Path(artifact.file_path)

    if not file_path.exists():
        logger.error(
            "Artifact file missing from disk: %s  path=%s",
            artifact.artifact_id, artifact.file_path,
        )
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail      = (
                f"Artifact file '{artifact.file_name}' was generated but is no "
                f"longer present on disk. The server may have been restarted or "
                f"the storage directory was cleared."
            ),
        )

    disposition = "inline" if inline else "attachment"
    content_type = artifact.content_type or "application/octet-stream"

    # Read bytes directly — avoids FileResponse quirks with CORS middleware
    try:
        content = file_path.read_bytes()
    except OSError as exc:
        logger.error("Cannot read artifact %s: %s", artifact.file_path, exc)
        raise HTTPException(
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail      = f"Could not read artifact file: {exc}",
        ) from exc

    return Response(
        content      = content,
        media_type   = content_type,
        headers      = {
            "Content-Disposition": (
                f'{disposition}; filename="{artifact.file_name}"'
            ),
            "Content-Length": str(len(content)),
            # Allow cross-origin access to these headers
            "Access-Control-Expose-Headers": "Content-Disposition, Content-Length",
        },
    )