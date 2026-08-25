"""
Pydantic schemas for the POST /generate endpoint.

Request → GenerateRequest
Response → GenerateResponse (wraps all agent outputs)

All schemas use Pydantic v2 syntax with full type annotations,
field validators, and JSON examples via model_config.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ─────────────────────────────────────────────────────────────────────────────
# Request schema
# ─────────────────────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    """Request body for POST /generate.

    Attributes:
        problem_statement: The user's raw problem description.
            Must be between 20 and 5 000 characters.
            Leading / trailing whitespace is stripped automatically.
        project_name: Optional human-readable project name.
            Defaults to the first 60 chars of the problem statement.
        max_revision_iterations: Override the server default revision cap
            (1–10).  Useful for quick prototyping (set to 1) or
            thoroughness (set to 10).
        options: Free-form key/value pairs for future extensibility
            (e.g. target language, framework preference).
    """

    problem_statement: str = Field(
        ...,
        min_length=20,
        max_length=5_000,
        description="Raw problem description / requirements from the user.",
        examples=["Build a Library Management System with book cataloguing, "
                  "member management, and borrowing/return tracking."],
    )
    project_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=120,
        description="Optional project name.  Derived from problem_statement if omitted.",
        examples=["Library Management System"],
    )
    max_revision_iterations: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum tester→developer revision loop iterations.",
        examples=[3],
    )
    options: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional feature flags and overrides.",
        examples=[{"language": "python", "framework": "fastapi"}],
    )

    @field_validator("problem_statement", mode="before")
    @classmethod
    def strip_problem_statement(cls, v: str) -> str:
        """Strip whitespace from the problem statement.

        Args:
            v: Raw problem statement string.

        Returns:
            Stripped string.

        Raises:
            ValueError: If the result is blank after stripping.
        """
        stripped = str(v).strip()
        if not stripped:
            raise ValueError("problem_statement cannot be blank.")
        return stripped

    @model_validator(mode="after")
    def derive_project_name(self) -> "GenerateRequest":
        """Derive project_name from problem_statement if not provided.

        Returns:
            Self with project_name populated.
        """
        if not self.project_name:
            # Use first 60 chars of the problem statement as the project name
            first_line = self.problem_statement.split("\n")[0].strip()
            self.project_name = first_line[:60].rstrip(".,;:")
        return self

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "problem_statement": (
                        "Build a Library Management System with book cataloguing, "
                        "member management, and borrowing/return tracking."
                    ),
                    "project_name": "Library Management System",
                    "max_revision_iterations": 3,
                    "options": {},
                }
            ]
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# Agent output sub-schemas (embedded in GenerateResponse)
# ─────────────────────────────────────────────────────────────────────────────

class RequirementsOutput(BaseModel):
    """Structured output from the Requirements Agent.

    Attributes:
        document: Full requirements document (Markdown).
        clarification_questions: Unresolved ambiguities.
        elapsed_seconds: Wall-clock time for this agent.
    """

    document: str = Field(description="Full Markdown requirements document.")
    clarification_questions: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class ArchitectureOutput(BaseModel):
    """Structured output from the Architect Agent.

    Attributes:
        document: Full architecture specification (Markdown).
        open_questions: Unresolved architectural decisions.
        elapsed_seconds: Wall-clock time for this agent.
    """

    document: str = Field(description="Full Markdown architecture document.")
    open_questions: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class GeneratedFileSchema(BaseModel):
    """Metadata for a single generated source code file.

    Attributes:
        file_path: Path relative to the project root.
        description: One-sentence file description.
        language: Programming language (e.g. 'python').
        dependencies: List of pip package names used.
        content: Full file source code.
    """

    file_path: str
    description: str = ""
    language: str = "python"
    dependencies: list[str] = Field(default_factory=list)
    content: str


class CodeOutput(BaseModel):
    """Structured output from the Developer Agent.

    Attributes:
        files: All generated source code files.
        file_count: Total number of files generated.
        implementation_notes: Developer decisions and notes.
        missing_info: Assumptions made due to ambiguous architecture.
        elapsed_seconds: Wall-clock time for this agent.
    """

    files: list[GeneratedFileSchema] = Field(default_factory=list)
    file_count: int = Field(default=0, ge=0)
    implementation_notes: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class BugReportSchema(BaseModel):
    """A single bug identified by the Tester Agent.

    Attributes:
        id: Stable bug identifier (e.g. 'BUG-001').
        file: File path where the bug was found.
        line: Source line number (if known).
        severity: 'critical' | 'high' | 'medium' | 'low'.
        category: 'logic' | 'security' | 'performance' | 'style'.
        description: What the bug is.
        suggestion: How to fix it.
        status: 'open' | 'fixed' | 'wont_fix' | 'acknowledged'.
        iteration: Which test iteration discovered this bug.
    """

    id: str
    file: str = ""
    line: Optional[int] = None
    severity: str = Field(
        default="low",
        pattern="^(critical|high|medium|low)$",
    )
    category: str = "logic"
    description: str
    suggestion: str = ""
    status: str = Field(default="open", pattern="^(open|fixed|wont_fix|acknowledged)$")
    iteration: int = 0


class TestFileSchema(BaseModel):
    """Metadata for a single generated test file.

    Attributes:
        file_path: Path relative to project root.
        description: One-sentence description.
        content: Full pytest source code.
    """

    file_path: str
    description: str = ""
    content: str


class TestOutput(BaseModel):
    """Structured output from the Tester Agent.

    Attributes:
        test_files: All generated test files.
        test_file_count: Number of test files.
        potential_bugs: All bugs found across all iterations.
        severe_bug_count: Number of critical/high bugs in final pass.
        coverage_estimate: Qualitative coverage assessment.
        elapsed_seconds: Wall-clock time for this agent.
    """

    test_files: list[TestFileSchema] = Field(default_factory=list)
    test_file_count: int = Field(default=0, ge=0)
    potential_bugs: list[BugReportSchema] = Field(default_factory=list)
    severe_bug_count: int = Field(default=0, ge=0)
    coverage_estimate: str = ""
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class DocumentationFileSchema(BaseModel):
    """Metadata for a single generated documentation file.

    Attributes:
        document_type: 'readme' | 'installation' | 'api_reference' |
                       'developer_guide' | 'index'.
        file_name: File name including .md extension.
        title: Document title.
        content: Full Markdown content.
        word_count_estimate: Approximate word count.
    """

    document_type: str
    file_name: str
    title: str = ""
    content: str
    word_count_estimate: int = 0


class DocumentationOutput(BaseModel):
    """Structured output from the Documentation Agent.

    Attributes:
        documents: All generated documentation files.
        document_count: Number of documents.
        assumptions: Assumptions made during doc generation.
        warnings: Warnings for the documentation consumer.
        elapsed_seconds: Wall-clock time for this agent.
    """

    documents: list[DocumentationFileSchema] = Field(default_factory=list)
    document_count: int = Field(default=0, ge=0)
    assumptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0.0)


class RevisionRecordSchema(BaseModel):
    """A single entry in the revision history.

    Attributes:
        iteration: Revision attempt number (1-indexed).
        timestamp: ISO-8601 timestamp of when revision was triggered.
        severe_bug_count: Number of severe bugs in this iteration.
        medium_bug_count: Number of medium bugs in this iteration.
        low_bug_count: Number of low bugs in this iteration.
        bugs_addressed: List of bug IDs addressed in this revision.
        triggered_by: Human-readable reason for revision.
    """

    iteration: int
    timestamp: str
    severe_bug_count: int = 0
    medium_bug_count: int = 0
    low_bug_count: int = 0
    bugs_addressed: list[str] = Field(default_factory=list)
    triggered_by: str = ""


class StorageInfo(BaseModel):
    """Artefact storage details.

    Attributes:
        generation_id: Unique identifier for this generation run.
        storage_path: Absolute directory where files were saved.
        code_files: List of saved source code file paths.
        test_files: List of saved test file paths.
        doc_files: List of saved documentation file paths.
        total_files_saved: Total count of persisted files.
        total_bytes: Total size of all saved files in bytes.
    """

    generation_id: str
    storage_path: str
    code_files: list[str] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    doc_files: list[str] = Field(default_factory=list)
    total_files_saved: int = 0
    total_bytes: int = 0
    artifact_urls: dict[str, str] = Field(
        default_factory=dict,
        description="Download URLs for each canonical artifact type.",
    )


class PipelineMetrics(BaseModel):
    """Timing and iteration metrics for the full pipeline run.

    Attributes:
        total_elapsed_seconds: End-to-end wall-clock time.
        revision_iterations: Number of developer revision loops performed.
        max_revision_iterations: Configured revision cap.
        total_bugs_found: All bugs discovered across all iterations.
        total_files_generated: Total source code files.
        total_test_files: Total test files.
        total_doc_files: Total documentation files.
        pipeline_events_count: Number of WebSocket events emitted.
    """

    total_elapsed_seconds: float = 0.0
    revision_iterations: int = 0
    max_revision_iterations: int = 3
    total_bugs_found: int = 0
    total_files_generated: int = 0
    total_test_files: int = 0
    total_doc_files: int = 0
    pipeline_events_count: int = 0


# ─────────────────────────────────────────────────────────────────────────────
# Primary response schema
# ─────────────────────────────────────────────────────────────────────────────

class GenerateResponse(BaseModel):
    """Complete response from POST /generate.

    Contains structured outputs from every agent, storage information,
    pipeline metrics, and the revision history.

    Attributes:
        generation_id: Unique identifier for this run (UUID).
        project_name: Human-readable project name.
        problem_statement: Echo of the input problem statement.
        status: 'completed' | 'completed_with_bugs' | 'failed'.
        requirements: Output from the Requirements Agent.
        architecture: Output from the Architect Agent.
        code: Output from the Developer Agent.
        tests: Output from the Tester Agent.
        documentation: Output from the Documentation Agent.
        revision_history: Ordered list of revision iterations.
        storage: Information about where artefacts were saved.
        metrics: Timing and volume metrics for the pipeline run.
        created_at: ISO-8601 timestamp of when generation started.
        completed_at: ISO-8601 timestamp of when generation finished.
    """

    generation_id: str
    project_name: str
    problem_statement: str
    status: str = Field(
        description="'completed' | 'completed_with_bugs' | 'failed'"
    )

    # Agent outputs
    requirements: Optional[RequirementsOutput] = None
    architecture: Optional[ArchitectureOutput] = None
    code: Optional[CodeOutput] = None
    tests: Optional[TestOutput] = None
    documentation: Optional[DocumentationOutput] = None

    # Revision loop summary
    revision_history: list[RevisionRecordSchema] = Field(default_factory=list)

    # Storage and metrics
    storage: Optional[StorageInfo] = None
    metrics: PipelineMetrics = Field(default_factory=PipelineMetrics)

    # Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    completed_at: Optional[datetime] = None

    # Error information (populated when status == 'failed')
    error: Optional[str] = None

    model_config = {"arbitrary_types_allowed": True}


# ─────────────────────────────────────────────────────────────────────────────
# Status polling schemas (for async variant)
# ─────────────────────────────────────────────────────────────────────────────

class GenerationStatusResponse(BaseModel):
    """Response for GET /generate/{generation_id}/status.

    Attributes:
        generation_id: Unique run identifier.
        status: 'pending' | 'running' | 'completed' | 'failed'.
        current_agent: Agent currently executing.
        progress_pct: Percentage of agents completed.
        revision_iteration: Current revision loop count.
        severe_bug_count: Severe bugs in most recent test pass.
        completed_agents: Agents that have finished.
        message: Human-readable status message.
        created_at: When the generation was initiated.
    """

    generation_id: str
    status: str
    current_agent: str = ""
    progress_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    revision_iteration: int = 0
    severe_bug_count: int = 0
    completed_agents: list[str] = Field(default_factory=list)
    message: str = ""
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )