"""
Pydantic schemas for the generation pipeline API routes.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field, model_validator


class PipelineRunRequest(BaseModel):
    """
    Flexible request schema that accepts multiple field naming conventions.
    
    Canonical names (backend):       Alternative names (frontend might send):
      project_name               ←   name, title, projectName
      project_description        ←   description, projectDescription  
      user_requirements          ←   requirements, problem_statement,
                                     problemStatement, prompt, idea
      language                   ←   lang, tech_stack
      additional_notes           ←   notes, context, additionalNotes
    """

    # ── Canonical field names ─────────────────────────────────────────
    project_id:          Optional[str] = None
    project_name:        Optional[str] = None
    project_description: Optional[str] = None
    user_requirements:   Optional[str] = None
    language:            Optional[str] = None
    additional_notes:    Optional[str] = None

    # ── camelCase variants ────────────────────────────────────────────
    projectName:        Optional[str] = None
    projectDescription: Optional[str] = None
    userRequirements:   Optional[str] = None
    additionalNotes:    Optional[str] = None
    problemStatement:   Optional[str] = None

    # ── Short-form variants ───────────────────────────────────────────
    name:         Optional[str] = None
    title:        Optional[str] = None
    description:  Optional[str] = None
    requirements: Optional[str] = None
    problem:      Optional[str] = None
    prompt:       Optional[str] = None
    idea:         Optional[str] = None
    notes:        Optional[str] = None
    context:      Optional[str] = None
    lang:         Optional[str] = None

    model_config = {"populate_by_name": True}

    @model_validator(mode="after")
    def resolve_all_fields(self) -> "PipelineRunRequest":
        """Resolve all alternative field names to canonical names."""

        # ── project_name ──────────────────────────────────────────────
        if not self.project_name:
            self.project_name = (
                self.projectName
                or self.name
                or self.title
                or "Untitled Project"
            )

        # ── project_description ───────────────────────────────────────
        if not self.project_description:
            self.project_description = (
                self.projectDescription
                or self.description
                or ""
            )

        # ── user_requirements ─────────────────────────────────────────
        if not self.user_requirements:
            self.user_requirements = (
                self.userRequirements
                or self.requirements
                or self.problemStatement
                or self.problem
                or self.prompt
                or self.idea
                or ""
            )

        # ── language ──────────────────────────────────────────────────
        if not self.language:
            self.language = self.lang or "Python"

        # ── additional_notes ──────────────────────────────────────────
        if not self.additional_notes:
            self.additional_notes = (
                self.additionalNotes
                or self.notes
                or self.context
                or ""
            )

        # ── Fallback: build requirements from description ─────────────
        if not self.user_requirements or len(self.user_requirements.strip()) < 5:
            self.user_requirements = (
                f"Build a software application called '{self.project_name}'. "
                f"{self.project_description or 'No additional description provided.'}"
            )

        return self


class PipelineStatusResponse(BaseModel):
    """Response schema for pipeline status polling."""
    project_id:         str
    pipeline_status:    str
    current_agent:      str       = ""
    completed_agents:   list[str] = []
    progress_pct:       float     = 0.0
    message:            str       = ""
    revision_iteration: int       = 0
    error:              Optional[str] = None


class PipelineResultResponse(BaseModel):
    """Full pipeline result returned after completion."""
    project_id:            str
    success:               bool
    pipeline_status:       str
    completed_agents:      list[str]      = []
    total_elapsed_seconds: float          = 0.0
    generated_file_count:  int            = 0
    test_file_count:       int            = 0
    doc_file_count:        int            = 0
    revision_iterations:   int            = 0
    total_bugs_found:      int            = 0
    artifacts:             dict[str, Any] = {}
    events:                list[Any]      = []
    error:                 Optional[str]  = None


class NodeInfo(BaseModel):
    """Single graph node descriptor."""
    name:     str
    function: str


class EdgeInfo(BaseModel):
    """Single graph edge descriptor."""
    source:     str
    routing_fn: str
    targets:    list[str]


class PipelineTopologyResponse(BaseModel):
    """Static pipeline graph topology."""
    nodes:         list[NodeInfo]
    edges:         list[EdgeInfo]
    entry_node:    str
    terminal_node: str
    max_revisions: int = 3