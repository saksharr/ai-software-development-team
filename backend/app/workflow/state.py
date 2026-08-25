# app/workflow/state.py

"""
LangGraph Shared Pipeline State for AI Software Development Team.

This module defines the complete type system for the pipeline state
that flows through every agent node in the LangGraph graph.

Architecture:
    - PipelineState      : The master TypedDict (the graph's state)
    - Supporting TypedDicts: Nested structures for each domain area
    - Enums              : All valid string literal values
    - Factory Functions  : Safe state initialization helpers

Usage:
    from app.workflow.state import PipelineState, create_initial_state

    initial_state = create_initial_state(
        project_id="proj-uuid-123",
        project_name="E-Commerce API",
        problem_statement="Build a REST API for an e-commerce platform...",
    )
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from typing_extensions import TypedDict, Annotated
import operator


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1: ENUMERATIONS
# All valid string values for controlled vocabulary fields.
# Using (str, Enum) so values serialize to plain strings in JSON.
# ─────────────────────────────────────────────────────────────────────────────


class AgentRole(str, Enum):
    """
    Identifies which agent is currently active or produced an artifact.

    Values map directly to LangGraph node names — consistency is critical
    because the conditional edge router uses these values to route.
    """
    REQUIREMENTS = "requirements_agent"
    ARCHITECT    = "architect_agent"
    DEVELOPER    = "developer_agent"
    TESTER       = "tester_agent"
    DOCUMENTER   = "documenter_agent"


class PipelineStatus(str, Enum):
    """
    Lifecycle status of the entire pipeline run.

    Transitions (valid paths):
        INITIALIZING → IN_PROGRESS → COMPLETED
        INITIALIZING → IN_PROGRESS → FAILED
        IN_PROGRESS  → IN_PROGRESS  (revision loop)
        IN_PROGRESS  → CANCELLED

    This field is written ONLY by the orchestrator / node wrappers.
    Individual agents must NOT modify this field directly.
    """
    INITIALIZING = "initializing"   # State created, pipeline not yet started
    IN_PROGRESS  = "in_progress"    # At least one agent has started
    COMPLETED    = "completed"      # All agents finished, artifacts saved
    FAILED       = "failed"         # Unrecoverable error occurred
    CANCELLED    = "cancelled"      # User or system cancelled the run


class ReviewStatus(str, Enum):
    """
    The outcome of the Reviewer Agent's evaluation.

    Used by the conditional edge function route_after_review() to decide
    whether to loop back to the Developer Agent or proceed to Documenter.

    Transition map:
        PENDING          → (reviewer runs) → APPROVED or REVISION_NEEDED
        REVISION_NEEDED  → (developer revises) → PENDING (reset for next review)
        APPROVED         → (documenter runs) → pipeline ends

    FORCE_APPROVED is a special state set by the orchestrator when
    iteration_count >= MAX_ITERATIONS. It bypasses the review loop
    to prevent infinite cycling.
    """
    PENDING          = "pending"           # Review not yet performed
    APPROVED         = "approved"          # Reviewer approved all artifacts
    REVISION_NEEDED  = "revision_needed"   # Developer must revise code
    FORCE_APPROVED   = "force_approved"    # Max iterations reached, forced pass


class LogLevel(str, Enum):
    """
    Severity levels for pipeline log entries.
    Mirrors standard logging module levels for compatibility.
    """
    DEBUG    = "DEBUG"
    INFO     = "INFO"
    WARNING  = "WARNING"
    ERROR    = "ERROR"
    CRITICAL = "CRITICAL"


class ArtifactStatus(str, Enum):
    """
    Lifecycle status of an individual artifact (e.g., requirements doc).

    DRAFT     : Agent is still generating (streaming in progress)
    COMPLETE  : Agent finished, content is final for this iteration
    REVISED   : A newer version exists (content was updated by revision)
    FAILED    : Agent failed to produce this artifact
    """
    DRAFT    = "draft"
    COMPLETE = "complete"
    REVISED  = "revised"
    FAILED   = "failed"


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2: NESTED TypedDicts — ARTIFACT STRUCTURES
# One TypedDict per agent's output. Each agent owns exactly one.
# ─────────────────────────────────────────────────────────────────────────────


class FunctionalRequirement(TypedDict):
    """
    A single functional requirement extracted by the Requirements Agent.

    Fields:
        id          : Unique identifier within the project (e.g., "FR-001").
                      Used for traceability: tests reference these IDs.
        title       : Short label (≤ 10 words) for display in UI.
        description : Full natural-language description of the requirement.
        priority    : "must_have" | "should_have" | "nice_to_have"
                      (MoSCoW prioritization).
        actor       : The user role or system that triggers this requirement.
                      Example: "authenticated_user", "admin", "system".
    """
    id          : str
    title       : str
    description : str
    priority    : str
    actor       : str


class NonFunctionalRequirement(TypedDict):
    """
    A single non-functional requirement (quality attribute).

    Fields:
        id          : Unique identifier (e.g., "NFR-001").
        category    : Quality category. Examples:
                      "performance", "security", "scalability",
                      "reliability", "usability", "maintainability".
        description : Full description with measurable target if possible.
                      Example: "API endpoints must respond within 200ms
                                under 1000 concurrent users."
    """
    id          : str
    category    : str
    description : str


class RequirementsArtifact(TypedDict):
    """
    Complete output of the Requirements Agent.

    This is the FIRST artifact produced. All subsequent agents read
    this to align their output with what the user actually needs.

    Fields:
        raw_content             : The full, unstructured markdown text
                                  produced by the LLM. Preserved as-is
                                  for display in the UI artifact viewer.

        functional_requirements : Parsed list of FunctionalRequirement dicts.
                                  Extracted/structured from raw_content.
                                  Used by Tester Agent to ensure test coverage.

        non_functional_requirements: Parsed list of NonFunctionalRequirement.
                                  Used by Architect Agent for tech decisions.

        actors                  : List of system actors / user roles identified.
                                  Example: ["Customer", "Admin", "System"].
                                  Used to scope use cases and access control.

        use_cases               : List of high-level use case descriptions.
                                  Plain strings, not structured objects (MVP).
                                  Example: ["Customer places an order",
                                            "Admin manages product catalog"].

        constraints             : List of explicit constraints stated in the
                                  problem statement or inferred by the agent.
                                  Example: ["Must use PostgreSQL",
                                            "Must run on Linux"].

        assumptions             : Statements the agent assumed to be true
                                  because they were not explicitly stated.
                                  Important for human review / clarification.

        status                  : ArtifactStatus — tracks if this artifact
                                  is draft, complete, or has been revised.

        version                 : Integer starting at 1. Incremented each
                                  time the agent re-runs due to revision.

        agent_role              : Always AgentRole.REQUIREMENTS. Stored for
                                  traceability — you know who made this.

        created_at              : ISO-8601 UTC timestamp when agent started.
        completed_at            : ISO-8601 UTC timestamp when agent finished.
                                  None if status is DRAFT or FAILED.
    """
    raw_content                  : str
    functional_requirements      : list[FunctionalRequirement]
    non_functional_requirements  : list[NonFunctionalRequirement]
    actors                       : list[str]
    use_cases                    : list[str]
    constraints                  : list[str]
    assumptions                  : list[str]
    status                       : ArtifactStatus
    version                      : int
    agent_role                   : AgentRole
    created_at                   : str
    completed_at                 : Optional[str]


class ArchitectureComponent(TypedDict):
    """
    A single component in the system architecture.

    Fields:
        name         : Component name. Example: "AuthService", "Database".
        type         : Component category.
                       Example: "service", "database", "queue", "gateway".
        description  : What this component does and its responsibility.
        technology   : The specific technology used.
                       Example: "FastAPI", "PostgreSQL", "Redis", "Nginx".
        interfaces   : List of other component names this component talks to.
                       Example: ["Database", "CacheService"].
                       Used to describe the interaction topology.
    """
    name        : str
    type        : str
    description : str
    technology  : str
    interfaces  : list[str]


class ArchitectureArtifact(TypedDict):
    """
    Complete output of the Architect Agent.

    Fields:
        raw_content     : Full markdown architecture document from LLM.
                          Contains narrative, diagrams (ASCII), and rationale.

        overview        : 2-5 sentence summary of the chosen architecture
                          pattern. Example: "Layered REST API using FastAPI
                          with a PostgreSQL database. Authentication via JWT."

        components      : Structured list of ArchitectureComponent objects.
                          Used by Developer Agent to know what to implement.

        tech_stack      : dict mapping role to technology.
                          Example:
                          {
                            "language":  "Python 3.11",
                            "framework": "FastAPI",
                            "database":  "SQLite / PostgreSQL",
                            "testing":   "pytest",
                            "docs":      "Markdown"
                          }

        design_patterns : List of design patterns applied and why.
                          Example: ["Repository Pattern - decouples DB",
                                    "Dependency Injection - testability"].

        api_design      : High-level API design summary.
                          Describes endpoints, HTTP methods, auth strategy.
                          Not a full OpenAPI spec — that's in documentation.

        data_models     : List of entity names and their key fields.
                          Plain strings. Example:
                          ["User: id, email, password_hash, created_at",
                           "Product: id, name, price, stock_count"].

        security_notes  : List of security considerations and mitigations.
                          Example: ["JWT access tokens expire in 15 minutes",
                                    "Passwords hashed with bcrypt"].

        scalability_notes: Scalability design decisions.
                          Example: ["Stateless API — horizontal scaling ready",
                                    "DB connection pooling configured"].

        status, version, agent_role, created_at, completed_at:
                          Same semantics as RequirementsArtifact.
    """
    raw_content        : str
    overview           : str
    components         : list[ArchitectureComponent]
    tech_stack         : dict[str, str]
    design_patterns    : list[str]
    api_design         : str
    data_models        : list[str]
    security_notes     : list[str]
    scalability_notes  : list[str]
    status             : ArtifactStatus
    version            : int
    agent_role         : AgentRole
    created_at         : str
    completed_at       : Optional[str]


class CodeFile(TypedDict):
    """
    A single source code file produced by the Developer Agent.

    Fields:
        file_path   : Relative path from project root.
                      Example: "src/main.py", "src/models/user.py".
        language    : Programming language identifier.
                      Example: "python", "javascript", "typescript".
        content     : Complete file content as a string.
                      This is the raw source code — no truncation.
        description : 1-2 sentence explanation of this file's purpose.
                      Example: "FastAPI app factory with route registration
                                and middleware configuration."
    """
    file_path   : str
    language    : str
    content     : str
    description : str


class CodeArtifact(TypedDict):
    """
    Complete output of the Developer Agent.

    Fields:
        raw_content     : Full LLM output before parsing into files.
                          Preserved for debugging and UI display.

        files           : Parsed list of CodeFile objects.
                          Each represents one source file.
                          Order matters: foundational files first
                          (config, models, then routes, then main).

        file_tree       : Human-readable directory tree string.
                          Example:
                          "src/
                           ├── main.py
                           ├── config.py
                           └── models/
                               └── user.py"

        entry_point     : The file to run to start the application.
                          Example: "src/main.py", "index.js".

        dependencies    : List of external package dependencies.
                          Example: ["fastapi==0.104.0", "sqlalchemy==2.0.0"].
                          Used by Documenter Agent in setup instructions.

        setup_commands  : Ordered list of shell commands to set up project.
                          Example: ["python -m venv venv",
                                    "pip install -r requirements.txt",
                                    "python src/main.py"].

        revision_notes  : If this is a revised version (version > 1),
                          this field describes WHAT changed and WHY.
                          References specific review_feedback items fixed.
                          Empty string if version == 1.

        status, version, agent_role, created_at, completed_at:
                          Same semantics as RequirementsArtifact.
    """
    raw_content    : str
    files          : list[CodeFile]
    file_tree      : str
    entry_point    : str
    dependencies   : list[str]
    setup_commands : list[str]
    revision_notes : str
    status         : ArtifactStatus
    version        : int
    agent_role     : AgentRole
    created_at     : str
    completed_at   : Optional[str]


class TestCase(TypedDict):
    """
    A single test case definition produced by the Tester Agent.

    Fields:
        id                  : Unique test ID. Example: "TC-001".
        requirement_id      : The FR ID this test validates.
                              Example: "FR-003".
                              Provides requirements-to-test traceability.
        name                : Short test name (function name style).
                              Example: "test_user_can_register_with_valid_email".
        description         : Plain English description of what is being tested.
        test_type           : "unit" | "integration" | "e2e" | "edge_case".
        expected_result     : What a passing test should observe.
        file_path           : Path to the test file containing this test.
                              Example: "tests/test_auth.py".
    """
    id              : str
    requirement_id  : str
    name            : str
    description     : str
    test_type       : str
    expected_result : str
    file_path       : str


class TestFile(TypedDict):
    """
    A single test file (actual runnable test code).

    Fields:
        file_path   : Relative path from project root.
                      Example: "tests/test_auth.py".
        content     : Complete test file source code as a string.
        framework   : Testing framework used.
                      Example: "pytest", "jest", "unittest".
        description : What set of features/requirements this file covers.
    """
    file_path   : str
    content     : str
    framework   : str
    description : str


class TestsArtifact(TypedDict):
    """
    Complete output of the Tester Agent.

    Fields:
        raw_content     : Full LLM output (test plan + code) before parsing.

        test_plan       : Markdown string describing the overall test strategy.
                          Includes: scope, approach, tools, coverage goals.

        test_cases      : Structured list of TestCase objects (the test plan).
                          Each maps to a specific requirement.

        test_files      : List of TestFile objects (actual runnable code).
                          One file per logical grouping (e.g., per feature).

        coverage_summary: Plain text description of expected test coverage.
                          Example: "14 test cases covering all 8 FRs.
                                    Edge cases for auth and payment flows."

        run_command     : Shell command to execute the full test suite.
                          Example: "pytest tests/ -v --cov=src".

        status, version, agent_role, created_at, completed_at:
                          Same semantics as RequirementsArtifact.
    """
    raw_content      : str
    test_plan        : str
    test_cases       : list[TestCase]
    test_files       : list[TestFile]
    coverage_summary : str
    run_command      : str
    status           : ArtifactStatus
    version          : int
    agent_role       : AgentRole
    created_at       : str
    completed_at     : Optional[str]


class DocumentationArtifact(TypedDict):
    """
    Complete output of the Documentation Agent.

    This is the FINAL artifact. It synthesizes ALL prior artifacts
    into comprehensive developer documentation.

    Fields:
        raw_content     : Full LLM output before parsing into sections.

        readme          : Complete README.md content (markdown string).
                          Includes: project overview, features, quickstart.

        setup_guide     : Step-by-step installation and setup guide (markdown).
                          References CodeArtifact.setup_commands.
                          Includes: prerequisites, env vars, run instructions.

        api_reference   : API endpoint documentation (markdown).
                          Covers: all endpoints, request/response formats,
                          authentication, error codes, examples.

        developer_guide : Internal developer documentation (markdown).
                          Covers: architecture decisions, code structure,
                          how to add new features, contribution guide.

        deployment_guide: How to deploy the application (markdown).
                          Includes: environment config, production settings,
                          Docker instructions if applicable.

        status, version, agent_role, created_at, completed_at:
                          Same semantics as RequirementsArtifact.
    """
    raw_content     : str
    readme          : str
    setup_guide     : str
    api_reference   : str
    developer_guide : str
    deployment_guide: str
    status          : ArtifactStatus
    version         : int
    agent_role      : AgentRole
    created_at      : str
    completed_at    : Optional[str]


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3: CONTROL FLOW TypedDicts
# ─────────────────────────────────────────────────────────────────────────────


class ReviewFeedback(TypedDict):
    """
    Structured feedback from the Reviewer Agent directed at the Developer.

    This is written by the Reviewer Agent when review_status is
    REVISION_NEEDED. The Developer Agent reads this on the next iteration
    and uses it to produce a revised CodeArtifact.

    Fields:
        overall_assessment  : 2-5 sentence summary of the review outcome.
                              Always written, even when approving.

        issues              : List of specific, actionable issues found.
                              Each string should describe:
                              - What is wrong
                              - Where it is (file + line/function if possible)
                              - Why it is a problem
                              Example:
                              ["Missing input validation in POST /users endpoint
                                (src/routes/users.py). Allows SQL injection.",
                               "No error handling around database calls in
                                UserRepository.create() (src/repos/user.py)."]

        suggestions         : List of improvement suggestions (non-blocking).
                              These are "nice to have" changes, not required
                              for approval. Developer may choose to apply them.

        approved_components : List of component names or files that look good
                              and should NOT be changed in the revision.
                              Helps the developer know what to keep intact.

        requires_revision   : Boolean flag. True when review_status is
                              REVISION_NEEDED. Used by edge router as
                              a quick check without parsing review_status.

        iteration           : Which iteration this feedback belongs to.
                              Matches iteration_count at time of review.
                              Used to display feedback history in UI.

        reviewed_at         : ISO-8601 UTC timestamp when review was completed.
    """
    overall_assessment  : str
    issues              : list[str]
    suggestions         : list[str]
    approved_components : list[str]
    requires_revision   : bool
    iteration           : int
    reviewed_at         : str


class PipelineError(TypedDict):
    """
    Records an unrecoverable error that caused pipeline failure.

    Written by node wrappers when an agent raises an uncaught exception.
    Causes pipeline_status to transition to FAILED.

    Fields:
        agent           : Which agent failed (AgentRole value or "orchestrator").
        error_type      : Exception class name. Example: "LLMTimeoutError".
        error_message   : Human-readable error description.
        traceback       : Full Python traceback string for debugging.
                          Empty string in production logs (security).
        occurred_at     : ISO-8601 UTC timestamp of the failure.
        is_retryable    : Whether the pipeline can be retried from this point.
                          True for transient errors (LLM timeout, network).
                          False for logic errors (invalid state, config error).
    """
    agent         : str
    error_type    : str
    error_message : str
    traceback     : str
    occurred_at   : str
    is_retryable  : bool


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4: OBSERVABILITY TypedDicts
# ─────────────────────────────────────────────────────────────────────────────


class LogEntry(TypedDict):
    """
    A single structured log entry appended to state["logs"].

    Why store logs in state?
    - LangGraph graph execution is async and distributed across nodes.
    - Storing logs in state ensures they survive graph checkpointing.
    - The UI can display a real-time log feed from the WS event stream.
    - Post-run analysis can query logs without needing external log storage.

    Fields:
        log_id      : UUID for this log entry. Useful for deduplication.

        timestamp   : ISO-8601 UTC timestamp with milliseconds.
                      Example: "2025-01-15T10:30:45.123Z"

        level       : LogLevel enum value (DEBUG, INFO, WARNING, ERROR, CRITICAL).

        agent       : Which agent emitted this log.
                      "orchestrator" for pipeline-level events.
                      AgentRole value for agent-specific events.

        message     : Human-readable log message.
                      Should be concise and descriptive.
                      Example: "Requirements analysis complete. Found 8 FRs."

        details     : Optional dict for structured data attached to this log.
                      Example: {"tokens_used": 2340, "duration_sec": 12.5}
                      None if no additional context needed.

        phase       : Which pipeline phase this log belongs to.
                      Matches AgentRole value or "pipeline".
                      Used for filtering logs by phase in the UI.
    """
    log_id    : str
    timestamp : str
    level     : LogLevel
    agent     : str
    message   : str
    details   : Optional[dict]
    phase     : str


class AgentTimestamp(TypedDict):
    """
    Timing record for a single agent's execution in one iteration.

    Fields:
        started_at      : ISO-8601 UTC timestamp when agent node began.
        completed_at    : ISO-8601 UTC timestamp when agent node finished.
                          None if agent has not yet finished.
        duration_sec    : Computed float: completed_at - started_at in seconds.
                          None until completed_at is set.
        tokens_used     : Total LLM tokens consumed by this agent invocation.
                          Sum of prompt tokens + completion tokens.
        iteration       : Which pipeline iteration this timing belongs to.
                          Matches iteration_count at time of execution.
    """
    started_at    : str
    completed_at  : Optional[str]
    duration_sec  : Optional[float]
    tokens_used   : int
    iteration     : int


class PipelineTimestamps(TypedDict):
    """
    Complete timing record for the entire pipeline run.

    Why timestamps in state (not just DB)?
    - Available to every agent without a DB query.
    - Survives graph checkpointing for replay/debugging.
    - Enables real-time duration calculation in the UI.

    Fields:
        pipeline_started_at   : ISO-8601 UTC timestamp when the pipeline
                                was triggered (before any agent ran).
                                Set by the initializer, never modified.

        pipeline_completed_at : ISO-8601 UTC timestamp when the last agent
                                (Documenter) finished successfully.
                                None until pipeline reaches COMPLETED.

        pipeline_failed_at    : ISO-8601 UTC timestamp if pipeline failed.
                                None unless pipeline_status == FAILED.

        total_duration_sec    : Total wall-clock seconds from start to
                                completion/failure. None until finished.

        total_tokens_used     : Sum of all tokens used across all agents
                                across all iterations. Updated after each
                                agent completes.

        agent_timings         : dict mapping AgentRole value to a list of
                                AgentTimestamp objects.

                                WHY A LIST?
                                Because an agent may run multiple times
                                (Developer runs again on revision).
                                Each run gets its own AgentTimestamp entry.

                                Structure:
                                {
                                  "developer_agent": [
                                    {started_at: "...", iteration: 1, ...},
                                    {started_at: "...", iteration: 2, ...}
                                  ]
                                }
    """
    pipeline_started_at   : str
    pipeline_completed_at : Optional[str]
    pipeline_failed_at    : Optional[str]
    total_duration_sec    : Optional[float]
    total_tokens_used     : int
    agent_timings         : dict[str, list[AgentTimestamp]]


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5: METADATA TypedDicts
# ─────────────────────────────────────────────────────────────────────────────


class PipelineConfig(TypedDict):
    """
    Immutable configuration for this pipeline run.

    Set once at initialization. No agent should modify this.
    Provides agents with runtime context and limits.

    Fields:
        model_name      : OpenAI model identifier.
                          Example: "gpt-4o", "gpt-4o-mini".

        temperature     : LLM temperature for this run (0.0 - 1.0).
                          Lower = more deterministic.
                          Recommended: 0.2-0.4 for code generation.

        max_tokens      : Maximum tokens per LLM call.
                          Example: 4096, 8192.

        max_iterations  : Maximum number of review-revision cycles allowed.
                          After this many iterations, review_status is
                          force-set to FORCE_APPROVED.
                          Default: 3.

        streaming       : Whether to stream LLM tokens to WebSocket.
                          True in production (real-time UI updates).
                          False in tests (faster, no WS needed).

        language        : Target programming language for code generation.
                          Example: "Python", "TypeScript", "Java".
                          Used to guide Developer and Tester agents.

        include_tests   : Whether to run the Tester Agent.
                          True in production. False for quick prototypes.

        include_docs    : Whether to run the Documenter Agent.
                          True in production. False for development runs.
    """
    model_name      : str
    temperature     : float
    max_tokens      : int
    max_iterations  : int
    streaming       : bool
    language        : str
    include_tests   : bool
    include_docs    : bool


class AgentMessage(TypedDict):
    """
    A message produced by an agent for inter-agent communication context.

    These are appended to state["agent_messages"] and provide a
    chronological log of what each agent produced/decided.
    Used by subsequent agents as additional context beyond raw artifacts.

    Fields:
        message_id  : UUID for this message. For deduplication.

        role        : Which agent sent this message (AgentRole value).
                      "user" for the initial human input message.

        content     : The message content. For most agents this is a
                      brief summary of what they produced.
                      For the Reviewer, this contains the review summary.

        iteration   : Which pipeline iteration this message was sent in.

        timestamp   : ISO-8601 UTC timestamp.
    """
    message_id  : str
    role        : str
    content     : str
    iteration   : int
    timestamp   : str


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 6: THE MASTER PIPELINE STATE
# This is the TypedDict that LangGraph uses as its graph state.
# Every node receives this and returns a partial update dict.
# ─────────────────────────────────────────────────────────────────────────────


class PipelineState(TypedDict):
    """
    Master shared state for the AI Software Development Team pipeline.

    This TypedDict is the single source of truth that flows through
    every node in the LangGraph StateGraph. LangGraph performs a
    shallow merge of each node's return dict into this state.

    FIELD OWNERSHIP MAP:
    ┌────────────────────────┬──────────────────────────────────────┐
    │ Field                  │ Written By                           │
    ├────────────────────────┼──────────────────────────────────────┤
    │ project_id             │ Initializer (read-only after)        │
    │ project_name           │ Initializer (read-only after)        │
    │ problem_statement      │ Initializer (read-only after)        │
    │ config                 │ Initializer (read-only after)        │
    ├────────────────────────┼──────────────────────────────────────┤
    │ requirements           │ requirements_agent node              │
    │ architecture           │ architect_agent node                 │
    │ code                   │ developer_agent node                 │
    │ tests                  │ tester_agent node                    │
    │ documentation          │ documenter_agent node                │
    ├────────────────────────┼──────────────────────────────────────┤
    │ review_status          │ reviewer_agent node (no reviewer     │
    │ review_feedback        │ agent in this design — reviewer      │
    │                        │ logic lives in conditional edge)     │
    ├────────────────────────┼──────────────────────────────────────┤
    │ iteration_count        │ orchestrator / graph (incremented    │
    │                        │ each time developer_node runs again) │
    │ current_agent          │ Each node sets this to itself        │
    │ pipeline_status        │ Orchestrator + node wrappers         │
    │ error                  │ Node wrappers on exception           │
    ├────────────────────────┼──────────────────────────────────────┤
    │ artifact_ids           │ Each node after saving to DB         │
    │ agent_messages         │ APPENDED by each node                │
    │ logs                   │ APPENDED by each node + orchestrator │
    │ timestamps             │ Updated by each node                 │
    └────────────────────────┴──────────────────────────────────────┘

    LANGGRAPH REDUCER NOTE:
    Fields marked with Annotated[list, operator.add] use LangGraph's
    reducer pattern. Instead of overwriting the list, LangGraph
    concatenates the new list onto the existing one.
    This is how logs and messages accumulate safely.
    """

    # ── PROJECT IDENTITY FIELDS ──────────────────────────────────────────────

    project_id: str
    """
    Unique identifier for this project. UUID string.
    Example: "550e8400-e29b-41d4-a716-446655440000"

    Set at state initialization from the database project record.
    Never modified. Used by all nodes to:
    - Save artifacts to the correct DB record
    - Broadcast WebSocket events to the correct room
    - Store files in the correct storage directory

    Immutable after initialization.
    """

    project_name: str
    """
    Human-readable name of the project.
    Example: "E-Commerce REST API"

    Set at initialization. Used by:
    - Documenter Agent: in README title, file names
    - Logger: in log messages for readability
    - WebSocket events: for UI display

    Immutable after initialization.
    """

    problem_statement: str
    """
    The original user-provided project description / requirements.
    Example: "Build a REST API for an e-commerce platform with user
              authentication, product catalog, shopping cart, and
              order management using Python and FastAPI."

    This is the ONLY input to the Requirements Agent.
    All subsequent agents receive structured artifacts, not this raw text.
    However, agents CAN reference it for context verification.

    Immutable after initialization. Never modified by any agent.
    """

    # ── ARTIFACT FIELDS ──────────────────────────────────────────────────────

    requirements: Optional[RequirementsArtifact]
    """
    Output of the Requirements Agent.

    None until the requirements_agent node completes.
    After completion: populated with a full RequirementsArtifact.

    READ BY:
    - Architect Agent  : to understand what to design for
    - Developer Agent  : to ensure code covers all requirements
    - Tester Agent     : to map test cases to requirement IDs
    - Documenter Agent : to write accurate feature documentation

    WRITTEN BY: requirements_agent node only.
    REVISED BY: requirements_agent node if explicitly triggered
                (not in default pipeline — Requirements is run once).
    """

    architecture: Optional[ArchitectureArtifact]
    """
    Output of the Architect Agent.

    None until the architect_agent node completes.
    After completion: populated with a full ArchitectureArtifact.

    READ BY:
    - Developer Agent  : to implement the designed components
    - Documenter Agent : to document architecture decisions

    WRITTEN BY: architect_agent node only.
    Like Requirements, Architecture is generated once and not revised
    in the default pipeline (Developer revises code, not design).
    """

    code: Optional[CodeArtifact]
    """
    Output of the Developer Agent.

    None until developer_agent node completes for the first time.
    After completion: populated with a CodeArtifact.

    This is the ONLY artifact that gets revised.
    On revision (review_status == REVISION_NEEDED):
    - version increments (1 → 2 → 3)
    - revision_notes explains what changed
    - status resets to DRAFT during generation, then COMPLETE

    READ BY:
    - Tester Agent     : to write tests against this code
    - Reviewer Agent   : to evaluate code quality
    - Documenter Agent : to reference implementation details

    WRITTEN BY: developer_agent node.
    REVISED BY: developer_agent node on subsequent iterations.
    """

    tests: Optional[TestsArtifact]
    """
    Output of the Tester Agent.

    None until tester_agent node completes.
    After completion: populated with a TestsArtifact.

    If code is revised (new iteration), tests are also re-generated
    to account for any structural changes in the revised code.

    READ BY:
    - Documenter Agent : to document how to run tests

    WRITTEN BY: tester_agent node.
    REVISED BY: tester_agent node if code was revised.
    """

    documentation: Optional[DocumentationArtifact]
    """
    Output of the Documentation Agent.

    None until documenter_agent node completes.
    After completion: populated with a DocumentationArtifact.

    This is the LAST artifact produced. It synthesizes all prior
    artifacts into a complete documentation package.

    READ BY: Nothing downstream (this is the terminal artifact).
    WRITTEN BY: documenter_agent node only. Generated once.
    """

    # ── CONTROL FLOW FIELDS ──────────────────────────────────────────────────

    review_status: ReviewStatus
    """
    Controls the pipeline's revision loop.

    This is the key field read by the conditional edge function
    route_after_review() to decide:
      - APPROVED / FORCE_APPROVED → proceed to documenter_agent
      - REVISION_NEEDED           → loop back to developer_agent

    Lifecycle:
      PENDING         (initial value)
        ↓  (after developer + tester complete)
      [reviewer logic runs in conditional edge]
        ↓  (decision made)
      APPROVED or REVISION_NEEDED
        ↓  (if REVISION_NEEDED and iteration_count < max_iterations)
      PENDING         (reset for next iteration)
        ↓  (if iteration_count >= max_iterations)
      FORCE_APPROVED

    WRITTEN BY:
    - Initializer sets PENDING
    - route_after_review() edge function sets APPROVED / REVISION_NEEDED
    - Orchestrator sets FORCE_APPROVED when max iterations reached
    - developer_node resets to PENDING at start of revision run
    """

    iteration_count: int
    """
    Number of times the Developer Agent has been executed.

    Starts at 0. Incremented by developer_node at the START of each run.
    After first run: iteration_count == 1.
    After first revision: iteration_count == 2.
    Maximum: config["max_iterations"] (default: 3).

    Used by:
    - route_after_review(): checks against max_iterations to decide
      whether to force-approve or allow another revision
    - developer_node: includes in revision_notes
    - reviewer_node: attaches to ReviewFeedback.iteration
    - UI: displays as "Iteration 2 of 3" progress indicator

    WRITTEN BY: developer_agent node (incremented on entry).
    """

    current_agent: Optional[AgentRole]
    """
    The AgentRole of the currently executing agent.

    None before pipeline starts, None after pipeline ends.
    Updated by each node at the very start of its execution.

    Used by:
    - WebSocket events: UI shows "Developer Agent is working..."
    - Logging: prefixes all log messages with current agent
    - Error handling: error records know which agent failed

    WRITTEN BY: each node sets this to its own AgentRole.
    """

    pipeline_status: PipelineStatus
    """
    Overall lifecycle status of the pipeline run.

    Transitions:
      INITIALIZING → IN_PROGRESS  (first node starts)
      IN_PROGRESS  → IN_PROGRESS  (revision loop continues)
      IN_PROGRESS  → COMPLETED    (documenter_node finishes)
      IN_PROGRESS  → FAILED       (unrecoverable error)
      IN_PROGRESS  → CANCELLED    (user or timeout cancels)

    This field is written by node wrappers and the orchestrator.
    Individual agent classes must NOT write to this field.

    WRITTEN BY: node wrappers and orchestrator.
    """

    error: Optional[PipelineError]
    """
    Records details of an unrecoverable pipeline failure.

    None during normal operation.
    Set when any node catches an exception it cannot recover from.
    Setting this field triggers the conditional edge to route to END.

    When set:
    - pipeline_status is simultaneously set to FAILED
    - WebSocket broadcasts WSEventPipelineFailed
    - DB project record is updated to status=failed

    WRITTEN BY: node wrappers (exception handlers).
    """

    # ── COMMUNICATION FIELDS ─────────────────────────────────────────────────

    agent_messages: Annotated[list[AgentMessage], operator.add]
    """
    Chronological list of messages from all agents.

    Uses LangGraph's reducer (operator.add) — each node APPENDS
    to this list by returning a list with new messages.
    LangGraph concatenates, not overwrites.

    Provides agents with a "conversation history" context.
    Each agent can read prior messages to understand what happened.

    The first entry is always the user's problem statement as a
    "user" role message. All agent entries follow chronologically.

    Example flow:
      [
        {role: "user",                content: "Build an e-commerce..."},
        {role: "requirements_agent",  content: "Found 8 FRs, 3 NFRs..."},
        {role: "architect_agent",     content: "Chose FastAPI + SQLite..."},
        {role: "developer_agent",     content: "Generated 6 source files..."},
        {role: "tester_agent",        content: "Created 14 test cases..."},
        {role: "developer_agent",     content: "Revised: fixed validation..."},
      ]

    WRITTEN BY: each node appends exactly one AgentMessage.
    REDUCER: operator.add (LangGraph concatenation).
    """

    review_feedback: Optional[ReviewFeedback]
    """
    Structured feedback from the most recent review evaluation.

    None until a review determines REVISION_NEEDED.
    Overwritten on each review (only most recent feedback matters
    to the developer — prior feedback was already addressed).

    READ BY:
    - developer_agent node: uses issues list to guide revision
    - UI: displays feedback to user so they can see what was wrong

    WRITTEN BY: the conditional edge / reviewer logic.
    Reset to None after developer successfully incorporates feedback?
    No — it's kept so the UI can show "what was fixed" in history.
    """

    # ── OBSERVABILITY FIELDS ─────────────────────────────────────────────────

    logs: Annotated[list[LogEntry], operator.add]
    """
    Append-only structured log of all pipeline events.

    Uses LangGraph's reducer (operator.add) — logs are NEVER overwritten.
    Each node appends its own log entries as a list.
    LangGraph concatenates them into the master log.

    Why in state?
    1. Available everywhere without importing a logger module.
    2. Survives LangGraph checkpointing (graph can be replayed).
    3. Can be serialized to DB or WebSocket events directly.
    4. Full audit trail for debugging failed pipelines.

    Every significant event should be logged:
    - Agent start / complete / error
    - LLM call start / end with token counts
    - Artifact save confirmation
    - Review decision
    - Revision triggers
    - Pipeline start / complete / failure

    WRITTEN BY: every node, orchestrator, and edge functions.
    REDUCER: operator.add (append-only).
    """

    timestamps: PipelineTimestamps
    """
    Complete timing record for the pipeline and all agents.

    A single PipelineTimestamps dict updated throughout the run.
    Contains: pipeline start/end times, per-agent timings, token totals.

    NOTE: This is NOT using operator.add because it's a dict, not a list.
    Nodes return an updated copy of the entire timestamps dict.
    The update is safe because only one node runs at a time (sequential).

    For per-agent timings:
    - Node writes started_at at the TOP of its execution
    - Node writes completed_at + duration_sec at the BOTTOM
    - Both writes are separate state updates (two returns possible)
      or combined in a single return at completion.

    WRITTEN BY: each node updates agent_timings[own_role].
                Orchestrator updates pipeline_started_at,
                pipeline_completed_at, total_duration_sec.
    """

    # ── METADATA FIELDS ──────────────────────────────────────────────────────

    config: PipelineConfig
    """
    Immutable runtime configuration for this pipeline execution.

    Contains: model name, temperature, max tokens, max iterations,
    streaming flag, target language, feature flags for tests/docs.

    Set at initialization. No agent should modify this.
    Agents READ this to configure their LLM calls.

    Why in state (not just Settings)?
    - Allows per-run configuration overrides (e.g., "use gpt-4o-mini
      for this quick test run").
    - Enables future UI feature: let users choose model per project.
    - Makes test setup simpler (inject config via state, not mocks).

    WRITTEN BY: initializer only. Read-only after that.
    """

    artifact_ids: dict[str, str]
    """
    Maps artifact type to the saved database artifact UUID.

    Keys are ArtifactType values (strings).
    Values are UUID strings of the saved Artifact DB rows.

    Example:
    {
      "REQUIREMENTS":  "artifact-uuid-1",
      "ARCHITECTURE":  "artifact-uuid-2",
      "SOURCE_CODE":   "artifact-uuid-3",
      "TEST_CASES":    "artifact-uuid-4",
      "REVIEW":        "artifact-uuid-5",
      "DOCUMENTATION": "artifact-uuid-6"
    }

    Set by each node AFTER successfully saving its artifact to DB.
    Used by the API layer to return artifact references to the frontend.
    Used by download endpoints to locate specific artifact files.

    WRITTEN BY: each node after ArtifactService.save_artifact() call.
    """


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 7: HELPER FUNCTIONS
# Utility functions for state initialization, updates, and queries.
# ─────────────────────────────────────────────────────────────────────────────


def _now_iso() -> str:
    """
    Returns the current UTC datetime as an ISO-8601 string with 'Z' suffix.

    Example: "2025-01-15T10:30:45.123456Z"

    Used consistently across all timestamp fields to ensure
    uniform format and UTC timezone.
    """
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _new_uuid() -> str:
    """Returns a new UUID4 as a lowercase hyphenated string."""
    return str(uuid.uuid4())


def create_initial_state(
    project_id       : str,
    project_name     : str,
    problem_statement: str,
    config           : Optional[PipelineConfig] = None,
) -> PipelineState:
    """
    Factory function that creates a valid, fully-initialized PipelineState.

    This is the ONLY place where a new PipelineState should be created.
    Never construct PipelineState dicts manually — use this function.

    Why a factory?
    - Guarantees all required fields have valid defaults.
    - Prevents KeyError crashes from missing Optional fields.
    - Single place to update when new fields are added.
    - Makes tests simpler: override only the fields you care about.

    Args:
        project_id        : UUID string of the project DB record.
        project_name      : Human-readable project name.
        problem_statement : User's raw project description/requirements.
        config            : Optional PipelineConfig override. If None,
                            uses default_pipeline_config() values.

    Returns:
        PipelineState: A fully initialized state ready for LangGraph.

    Usage:
        state = create_initial_state(
            project_id="proj-123",
            project_name="E-Commerce API",
            problem_statement="Build a REST API for...",
        )
        graph.invoke(state, config={"configurable": {"thread_id": "proj-123"}})
    """
    now = _now_iso()
    pipeline_config = config or default_pipeline_config()

    initial_message: AgentMessage = {
        "message_id" : _new_uuid(),
        "role"       : "user",
        "content"    : problem_statement,
        "iteration"  : 0,
        "timestamp"  : now,
    }

    initial_log: LogEntry = {
        "log_id"    : _new_uuid(),
        "timestamp" : now,
        "level"     : LogLevel.INFO,
        "agent"     : "orchestrator",
        "message"   : f"Pipeline initialized for project: {project_name}",
        "details"   : {
            "project_id"  : project_id,
            "model"       : pipeline_config["model_name"],
            "max_iter"    : pipeline_config["max_iterations"],
            "language"    : pipeline_config["language"],
        },
        "phase"     : "pipeline",
    }

    initial_timestamps: PipelineTimestamps = {
        "pipeline_started_at"   : now,
        "pipeline_completed_at" : None,
        "pipeline_failed_at"    : None,
        "total_duration_sec"    : None,
        "total_tokens_used"     : 0,
        "agent_timings"         : {role.value: [] for role in AgentRole},
    }

    return PipelineState(
        # ── Project Identity ─────────────────────────────────────────────────
        project_id        = project_id,
        project_name      = project_name,
        problem_statement = problem_statement,

        # ── Artifacts (all None until agents run) ────────────────────────────
        requirements  = None,
        architecture  = None,
        code          = None,
        tests         = None,
        documentation = None,

        # ── Control Flow ─────────────────────────────────────────────────────
        review_status    = ReviewStatus.PENDING,
        iteration_count  = 0,
        current_agent    = None,
        pipeline_status  = PipelineStatus.INITIALIZING,
        error            = None,

        # ── Communication ────────────────────────────────────────────────────
        agent_messages  = [initial_message],
        review_feedback = None,

        # ── Observability ────────────────────────────────────────────────────
        logs       = [initial_log],
        timestamps = initial_timestamps,

        # ── Metadata ─────────────────────────────────────────────────────────
        config       = pipeline_config,
        artifact_ids = {},
    )


def default_pipeline_config() -> PipelineConfig:
    """
    Returns a PipelineConfig with production-ready default values.

    Override specific fields for testing or per-project customization.

    Usage:
        config = default_pipeline_config()
        config["model_name"] = "gpt-4o-mini"    # cheaper model for testing
        config["include_docs"] = False            # skip docs for quick run
        state = create_initial_state(..., config=config)
    """
    return PipelineConfig(
        model_name      = "gpt-4o",
        temperature     = 0.3,
        max_tokens      = 4096,
        max_iterations  = 3,
        streaming       = True,
        language        = "Python",
        include_tests   = True,
        include_docs    = True,
    )


def make_log_entry(
    agent   : str,
    message : str,
    level   : LogLevel = LogLevel.INFO,
    phase   : str = "pipeline",
    details : Optional[dict] = None,
) -> LogEntry:
    """
    Creates a single LogEntry dict with auto-populated timestamp and ID.

    Used by every node to create log entries before appending to state.

    Args:
        agent   : AgentRole value or "orchestrator".
        message : Human-readable log message.
        level   : LogLevel severity. Default: INFO.
        phase   : Pipeline phase identifier. Default: "pipeline".
        details : Optional structured data dict.

    Returns:
        LogEntry: Ready to include in the logs list returned by a node.

    Usage in a node:
        return {
            "logs": [
                make_log_entry(
                    agent   = AgentRole.REQUIREMENTS.value,
                    message = "Requirements analysis complete. Found 8 FRs.",
                    details = {"fr_count": 8, "nfr_count": 3},
                    phase   = AgentRole.REQUIREMENTS.value,
                )
            ]
        }
    """
    return LogEntry(
        log_id    = _new_uuid(),
        timestamp = _now_iso(),
        level     = level,
        agent     = agent,
        message   = message,
        details   = details,
        phase     = phase,
    )


def make_agent_message(
    role      : str,
    content   : str,
    iteration : int,
) -> AgentMessage:
    """
    Creates a single AgentMessage dict with auto-populated ID and timestamp.

    Args:
        role      : AgentRole value or "user".
        content   : Brief summary of what the agent produced or decided.
        iteration : Current iteration_count value.

    Returns:
        AgentMessage: Ready to include in agent_messages list returned by a node.

    Usage in a node:
        return {
            "agent_messages": [
                make_agent_message(
                    role      = AgentRole.REQUIREMENTS.value,
                    content   = "Requirements analysis complete. Identified 8 "
                                "functional and 3 non-functional requirements.",
                    iteration = state["iteration_count"],
                )
            ]
        }
    """
    return AgentMessage(
        message_id = _new_uuid(),
        role       = role,
        content    = content,
        iteration  = iteration,
        timestamp  = _now_iso(),
    )


def make_agent_timestamp(
    iteration   : int,
    tokens_used : int = 0,
) -> AgentTimestamp:
    """
    Creates an AgentTimestamp for the START of an agent's execution.

    completed_at and duration_sec are None (set later via finalize_timestamp).

    Args:
        iteration   : Current iteration_count.
        tokens_used : Initial token count (0 at start; updated at end).

    Returns:
        AgentTimestamp with started_at set to now, completed_at as None.

    Usage:
        At the START of developer_node:
            ts = make_agent_timestamp(iteration=state["iteration_count"])

        At the END of developer_node:
            ts = finalize_agent_timestamp(ts, tokens_used=3421)
    """
    return AgentTimestamp(
        started_at   = _now_iso(),
        completed_at = None,
        duration_sec = None,
        tokens_used  = tokens_used,
        iteration    = iteration,
    )


def finalize_agent_timestamp(
    timestamp   : AgentTimestamp,
    tokens_used : int,
) -> AgentTimestamp:
    """
    Finalizes an AgentTimestamp at the END of an agent's execution.

    Computes duration_sec from started_at to now.
    Sets completed_at to now.
    Updates tokens_used with actual count.

    Args:
        timestamp   : The AgentTimestamp created by make_agent_timestamp().
        tokens_used : Total tokens consumed by this agent invocation.

    Returns:
        AgentTimestamp: Updated with completed_at, duration_sec, tokens_used.

    Usage:
        ts = finalize_agent_timestamp(ts, tokens_used=callback.total_tokens)
        # Then update state timestamps:
        updated_timestamps = {**state["timestamps"]}
        updated_timestamps["agent_timings"][AgentRole.DEVELOPER.value][-1] = ts
        updated_timestamps["total_tokens_used"] += tokens_used
    """
    now_str = _now_iso()
    now_dt  = datetime.fromisoformat(now_str.replace("Z", "+00:00"))

    started_at_str = timestamp["started_at"]
    started_dt     = datetime.fromisoformat(started_at_str.replace("Z", "+00:00"))

    duration = (now_dt - started_dt).total_seconds()

    return AgentTimestamp(
        started_at   = timestamp["started_at"],
        completed_at = now_str,
        duration_sec = round(duration, 3),
        tokens_used  = tokens_used,
        iteration    = timestamp["iteration"],
    )


def create_review_feedback(
    overall_assessment  : str,
    issues              : list[str],
    suggestions         : list[str],
    approved_components : list[str],
    requires_revision   : bool,
    iteration           : int,
) -> ReviewFeedback:
    """
    Creates a ReviewFeedback dict with auto-populated reviewed_at timestamp.

    Used by the conditional edge / reviewer logic after evaluating artifacts.

    Args:
        overall_assessment  : Summary of the review.
        issues              : Actionable problems found (blocking).
        suggestions         : Non-blocking improvement ideas.
        approved_components : Files/components that are acceptable.
        requires_revision   : True if REVISION_NEEDED, False if APPROVED.
        iteration           : Current iteration_count.

    Returns:
        ReviewFeedback: Ready to set as state["review_feedback"].
    """
    return ReviewFeedback(
        overall_assessment  = overall_assessment,
        issues              = issues,
        suggestions         = suggestions,
        approved_components = approved_components,
        requires_revision   = requires_revision,
        iteration           = iteration,
        reviewed_at         = _now_iso(),
    )


def create_pipeline_error(
    agent        : str,
    error_type   : str,
    error_message: str,
    traceback    : str = "",
    is_retryable : bool = False,
) -> PipelineError:
    """
    Creates a PipelineError dict for use when an agent fails fatally.

    Args:
        agent         : AgentRole value or "orchestrator".
        error_type    : Exception class name.
        error_message : Human-readable error description.
        traceback     : Full traceback string (empty in production).
        is_retryable  : True for transient errors (timeouts, network).

    Returns:
        PipelineError: Ready to set as state["error"].

    Usage in a node wrapper:
        except LLMTimeoutError as e:
            return {
                "pipeline_status" : PipelineStatus.FAILED,
                "current_agent"   : None,
                "error"           : create_pipeline_error(
                    agent         = AgentRole.DEVELOPER.value,
                    error_type    = type(e).__name__,
                    error_message = str(e),
                    is_retryable  = True,
                ),
                "logs": [
                    make_log_entry(
                        agent   = AgentRole.DEVELOPER.value,
                        message = f"Fatal error: {e}",
                        level   = LogLevel.CRITICAL,
                        phase   = AgentRole.DEVELOPER.value,
                        details = {"error_type": type(e).__name__},
                    )
                ],
            }
    """
    return PipelineError(
        agent         = agent,
        error_type    = error_type,
        error_message = error_message,
        traceback     = traceback,
        occurred_at   = _now_iso(),
        is_retryable  = is_retryable,
    )


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 8: STATE QUERY HELPERS
# Read-only functions that extract meaningful information from state.
# These prevent scattered logic across nodes and edge functions.
# ─────────────────────────────────────────────────────────────────────────────


def is_pipeline_complete(state: PipelineState) -> bool:
    """Returns True if the pipeline has successfully completed."""
    return state["pipeline_status"] == PipelineStatus.COMPLETED


def is_pipeline_failed(state: PipelineState) -> bool:
    """Returns True if the pipeline has failed unrecoverably."""
    return state["pipeline_status"] == PipelineStatus.FAILED


def needs_revision(state: PipelineState) -> bool:
    """
    Returns True if the developer should run again.

    Used by the conditional edge route_after_review().
    Returns True only if:
    - review_status is REVISION_NEEDED (not FORCE_APPROVED)
    - iteration_count is below max_iterations
    """
    return (
        state["review_status"]   == ReviewStatus.REVISION_NEEDED
        and state["iteration_count"] < state["config"]["max_iterations"]
    )


def is_approved(state: PipelineState) -> bool:
    """
    Returns True if code is approved and pipeline should proceed to docs.

    Handles both genuine approval and forced approval at max iterations.
    """
    return state["review_status"] in (
        ReviewStatus.APPROVED,
        ReviewStatus.FORCE_APPROVED,
    )


def get_total_tokens(state: PipelineState) -> int:
    """Returns total tokens used across all agents and all iterations."""
    return state["timestamps"]["total_tokens_used"]


def get_all_artifacts(state: PipelineState) -> dict[str, object]:
    """
    Returns a dict of all currently available (non-None) artifacts.

    Keys are artifact type strings. Values are artifact TypedDicts.

    Useful for Documenter Agent which needs to read all prior artifacts.
    """
    artifact_map = {
        "requirements" : state["requirements"],
        "architecture" : state["architecture"],
        "code"         : state["code"],
        "tests"        : state["tests"],
        "documentation": state["documentation"],
    }
    return {k: v for k, v in artifact_map.items() if v is not None}


def get_completed_agents(state: PipelineState) -> list[str]:
    """
    Returns list of AgentRole values for agents that have completed.

    Checks agent_timings in timestamps — if completed_at is not None
    for at least one timing entry, the agent has run at least once.
    """
    completed = []
    timings = state["timestamps"]["agent_timings"]
    for role_value, timing_list in timings.items():
        if any(t["completed_at"] is not None for t in timing_list):
            completed.append(role_value)
    return completed


def get_revision_history(state: PipelineState) -> list[ReviewFeedback]:
    """
    Extracts all review feedback from agent messages (revision history).

    Returns list of AgentMessage dicts where role is "reviewer".
    Each represents one review cycle's feedback summary.

    Note: Only the latest ReviewFeedback is in state["review_feedback"].
    Full history is reconstructed from agent_messages for display.
    """
    return [
        msg for msg in state["agent_messages"]
        if msg["role"] == "reviewer"
    ]


def state_summary(state: PipelineState) -> dict:
    """
    Returns a compact summary dict of the current state.

    Used for:
    - WebSocket pipeline_status events (what to broadcast to UI)
    - Debug logging at pipeline boundaries
    - Health check endpoints

    Does NOT include large content fields (artifacts, logs).
    """
    return {
        "project_id"       : state["project_id"],
        "project_name"     : state["project_name"],
        "pipeline_status"  : state["pipeline_status"],
        "current_agent"    : state["current_agent"],
        "review_status"    : state["review_status"],
        "iteration_count"  : state["iteration_count"],
        "completed_agents" : get_completed_agents(state),
        "total_tokens"     : get_total_tokens(state),
        "artifacts_ready"  : list(get_all_artifacts(state).keys()),
        "has_error"        : state["error"] is not None,
        "error_message"    : (
            state["error"]["error_message"]
            if state["error"] else None
        ),
    }