"""
Pydantic schemas for the artifact API routes.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ArtifactSchema(BaseModel):
    """Single artifact metadata."""
    artifact_id:      str
    project_id:       str
    artifact_type:    str
    file_name:        str
    display_name:     str
    content_type:     str
    file_size_bytes:  int
    file_size_human:  str
    description:      str        = ""
    download_url:     str        = ""
    created_at:       Optional[datetime] = None

    model_config = {"from_attributes": True}


class ArtifactListResponse(BaseModel):
    """List of artifacts for a project."""
    project_id:       str
    total_count:      int
    total_size_bytes: int
    artifacts:        list[ArtifactSchema]