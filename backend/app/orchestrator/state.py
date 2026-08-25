"""
LangGraph shared state definition.

Complete AgentState TypedDict with full revision loop tracking.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from typing_extensions import TypedDict


# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

MAX_REVISION_ITERATIONS: int = 3
SEVERE_BUG_SEVERITIES: frozenset[str] = frozenset({"critical", "high"})


# ─────────────────────────────────────────────────────────────────────────────
# Sub-type aliases (plain dicts — NOT classes)
# ─────────────────────────────────────────────────────────────────────────────

GeneratedFile  = dict[str, Any]
TestFile       = dict[str, Any]
DocFile        = dict[str, Any]
BugReport      = dict[str, Any]
RevisionRecord = dict[str, Any]
PipelineEvent  = dict[str, Any]


# ─────────────────────────────────────────────────────────────────────────────
# Main state TypedDict
# ─────────────────────────────────────────────────────────────────────────────

class AgentState(TypedDict, total=False):
    """Shared state dict flowing through the full LangGraph pipeline."""

    # ── [IN] Project context ─────────────────────────────────────────────
    project_id:          str
    project_name:        str
    project_description: str
    user_requirements:   str
    language:            str   # e.g. "Python", "TypeScript"
    additional_notes:    str   # extra context from user

    # ── [SYS] Orchestration control ──────────────────────────────────────
    pipeline_status:       str   # pending | running | completed | failed | revision
    current_agent:         str
    last_completed_agent:  str
    completed_agents:      list[str]
    error_message:         Optional[str]
    pipeline_events:       list[PipelineEvent]
    pipeline_start_time:   str
    pipeline_end_time:     str
    total_elapsed_seconds: float

    # ── [LOOP] Revision loop tracking ────────────────────────────────────
    revision_iteration:       int
    max_revision_iterations:  int
    revision_history:         list[RevisionRecord]

    # ── [LOOP] Bug tracking ──────────────────────────────────────────────
    all_bug_reports:          list[BugReport]
    current_severe_bugs:      list[BugReport]
    current_medium_bugs:      list[BugReport]
    current_low_bugs:         list[BugReport]
    bugs_fixed_per_iteration: dict[str, int]
    revision_triggered_by:    str
    needs_revision:           bool

    # ── [REQ] Requirements Agent outputs ─────────────────────────────────
    requirements_document:                str
    requirements_metadata:                dict[str, Any]
    requirements_clarification_questions: list[str]
    requirements_elapsed_seconds:         float

    # Exposed by BA agent for downstream agents
    identified_actors:   list[str]
    feature_areas:       list[str]
    functional_reqs:     list[dict[str, Any]]
    non_functional_reqs: list[dict[str, Any]]

    # ── [ARCH] Architect Agent outputs ───────────────────────────────────
    architecture_document:     str
    architecture_metadata:     dict[str, Any]
    architect_open_questions:  list[str]
    architect_elapsed_seconds: float

    # Exposed by Architect agent for downstream agents
    tech_stack:      dict[str, Any]
    api_endpoints:   list[dict[str, Any]]
    database_tables: list[dict[str, Any]]
    system_modules:  list[dict[str, Any]]

    # ── [DEV] Developer Agent outputs ─────────────────────────────────────
    generated_code_document:         str
    generated_files:                 list[GeneratedFile]
    generated_file_paths:            list[str]
    developer_implementation_notes:  list[str]
    developer_missing_info:          list[str]
    developer_elapsed_seconds:       float
    developer_revision_context:      str
    developer_revision_notes:        list[str]

    # ── [TEST] Tester Agent outputs ───────────────────────────────────────
    test_document:           str
    test_files:              list[TestFile]
    test_coverage_estimate:  str
    potential_bugs:          list[BugReport]
    tester_elapsed_seconds:  float

    # ── [DOCS] Documentation Agent outputs ───────────────────────────────
    documentation_document:      str
    documentation_files:         list[DocFile]
    documentation_file_names:    list[str]
    documentation_markdown_map:  dict[str, str]
    readme_content:              str
    installation_guide_content:  str
    api_reference_content:       str
    developer_guide_content:     str
    docs_index_content:          str
    docs_assumptions:            list[str]
    docs_warnings:               list[str]
    docs_elapsed_seconds:        float


# ─────────────────────────────────────────────────────────────────────────────
# State factory
# ─────────────────────────────────────────────────────────────────────────────

def make_initial_state(
    project_id:              str,
    project_name:            str,
    project_description:     str,
    user_requirements:       str,
    language:                str = "Python",
    additional_notes:        str = "",
    max_revision_iterations: int = MAX_REVISION_ITERATIONS,
) -> AgentState:
    """Build a fully-initialised starting state for graph.invoke().

    Args:
        project_id:              Unique database identifier for this run.
        project_name:            Human-readable project name.
        project_description:     Short project description.
        user_requirements:       Raw requirements text from the user.
        language:                Target programming language (default: Python).
        additional_notes:        Any extra context from the user.
        max_revision_iterations: Override the default revision limit.

    Returns:
        Fully initialised AgentState dict.
    """
    return AgentState(
        # ── Project ──────────────────────────────────────────────────
        project_id          = project_id,
        project_name        = project_name,
        project_description = project_description,
        user_requirements   = user_requirements,
        language            = language,
        additional_notes    = additional_notes or "None provided",

        # ── System ───────────────────────────────────────────────────
        pipeline_status       = "pending",
        current_agent         = "",
        last_completed_agent  = "",
        completed_agents      = [],
        error_message         = None,
        pipeline_events       = [],
        pipeline_start_time   = datetime.now(timezone.utc).isoformat(),
        pipeline_end_time     = "",
        total_elapsed_seconds = 0.0,

        # ── Revision loop ─────────────────────────────────────────────
        revision_iteration       = 0,
        max_revision_iterations  = max_revision_iterations,
        revision_history         = [],
        all_bug_reports          = [],
        current_severe_bugs      = [],
        current_medium_bugs      = [],
        current_low_bugs         = [],
        bugs_fixed_per_iteration = {},
        revision_triggered_by    = "",
        needs_revision           = False,

        # ── Requirements ─────────────────────────────────────────────
        requirements_document                = "",
        requirements_metadata                = {},
        requirements_clarification_questions = [],
        requirements_elapsed_seconds         = 0.0,
        identified_actors                    = [],
        feature_areas                        = [],
        functional_reqs                      = [],
        non_functional_reqs                  = [],

        # ── Architecture ──────────────────────────────────────────────
        architecture_document     = "",
        architecture_metadata     = {},
        architect_open_questions  = [],
        architect_elapsed_seconds = 0.0,
        tech_stack                = {},
        api_endpoints             = [],
        database_tables           = [],
        system_modules            = [],

        # ── Developer ─────────────────────────────────────────────────
        generated_code_document        = "",
        generated_files                = [],
        generated_file_paths           = [],
        developer_implementation_notes = [],
        developer_missing_info         = [],
        developer_elapsed_seconds      = 0.0,
        developer_revision_context     = "",
        developer_revision_notes       = [],

        # ── Tester ────────────────────────────────────────────────────
        test_document          = "",
        test_files             = [],
        test_coverage_estimate = "",
        potential_bugs         = [],
        tester_elapsed_seconds = 0.0,

        # ── Documentation ─────────────────────────────────────────────
        documentation_document     = "",
        documentation_files        = [],
        documentation_file_names   = [],
        documentation_markdown_map = {},
        readme_content             = "",
        installation_guide_content = "",
        api_reference_content      = "",
        developer_guide_content    = "",
        docs_index_content         = "",
        docs_assumptions           = [],
        docs_warnings              = [],
        docs_elapsed_seconds       = 0.0,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Bug classification helpers
# ─────────────────────────────────────────────────────────────────────────────

def classify_bugs(
    bugs: list[BugReport],
) -> tuple[list[BugReport], list[BugReport], list[BugReport]]:
    """Partition bugs into (severe, medium, low).

    Args:
        bugs: Flat list of BugReport dicts from the Tester Agent.

    Returns:
        Tuple of (severe_bugs, medium_bugs, low_bugs).
    """
    severe: list[BugReport] = []
    medium: list[BugReport] = []
    low:    list[BugReport] = []

    for bug in bugs:
        sev = str(bug.get("severity", "low")).lower()
        if sev in SEVERE_BUG_SEVERITIES:
            severe.append(bug)
        elif sev == "medium":
            medium.append(bug)
        else:
            low.append(bug)

    return severe, medium, low


def has_severe_bugs(state: AgentState) -> bool:
    """Return True if current_severe_bugs is non-empty."""
    return len(state.get("current_severe_bugs", [])) > 0


def revision_limit_reached(state: AgentState) -> bool:
    """Return True if revision_iteration >= max_revision_iterations."""
    current   = state.get("revision_iteration", 0)
    max_iters = state.get("max_revision_iterations", MAX_REVISION_ITERATIONS)
    return current >= max_iters


def should_revise(state: AgentState) -> bool:
    """Return True if pipeline should loop back to Developer Agent."""
    return has_severe_bugs(state) and not revision_limit_reached(state)


def build_revision_context(state: AgentState) -> str:
    """Build a structured bug-report string for the developer revision prompt.

    Args:
        state: Current pipeline state after tester has run.

    Returns:
        Multi-line bug report string for injection into developer prompt.
    """
    iteration   = state.get("revision_iteration", 0)
    severe_bugs = state.get("current_severe_bugs", [])
    medium_bugs = state.get("current_medium_bugs", [])

    lines: list[str] = [
        "═══════════════════════════════════════════════════════",
        f"REVISION PASS {iteration} — BUG FIX CONTEXT",
        "═══════════════════════════════════════════════════════",
        "",
        "You are performing a REVISION of the previously generated code.",
        "The QA Tester Agent found the following bugs that MUST be fixed.",
        "",
        f"SEVERE BUGS (critical/high) — MUST FIX ({len(severe_bugs)} total):",
        "─────────────────────────────────────────────────────",
    ]

    for i, bug in enumerate(severe_bugs, start=1):
        lines.extend([
            f"  {i}. [{bug.get('severity', 'unknown').upper()}] "
            f"ID: {bug.get('id', f'BUG-{i:03d}')}",
            f"     File       : {bug.get('file', 'unknown')}",
            f"     Category   : {bug.get('category', 'unknown')}",
            f"     Description: {bug.get('description', '')}",
            f"     Suggestion : {bug.get('suggestion', '')}",
            "",
        ])

    if medium_bugs:
        lines.extend([
            f"MEDIUM BUGS (address if possible) — {len(medium_bugs)} total:",
            "─────────────────────────────────────────────────────",
        ])
        for i, bug in enumerate(medium_bugs, start=1):
            lines.append(
                f"  {i}. [MEDIUM] {bug.get('file', '')}: "
                f"{bug.get('description', '')}"
            )
        lines.append("")

    lines.extend([
        "INSTRUCTIONS:",
        "  1. Fix ALL severe bugs listed above.",
        "  2. Regenerate ONLY the affected files with COMPLETE content.",
        "  3. Do not introduce new bugs while fixing.",
        "  4. Explain each fix in the notes field of the JSON response.",
    ])

    return "\n".join(lines)


def build_revision_record(state: AgentState) -> RevisionRecord:
    """Construct a RevisionRecord dict for the revision history.

    NOTE: RevisionRecord is a plain dict alias, NOT a class.
    Use this factory function to create instances.

    Args:
        state: Current pipeline state when revision is triggered.

    Returns:
        RevisionRecord dict to append to state['revision_history'].
    """
    severe_bugs = state.get("current_severe_bugs", [])
    medium_bugs = state.get("current_medium_bugs", [])
    low_bugs    = state.get("current_low_bugs",    [])

    # Build as plain dict — RevisionRecord is a type alias, not a class
    return {
        "iteration":        state.get("revision_iteration", 0),
        "triggered_by":     state.get("revision_triggered_by", "severe_bugs"),
        "timestamp":        datetime.now(timezone.utc).isoformat(),
        "bugs_addressed":   [b.get("id", "") for b in severe_bugs],
        "severe_bug_count": len(severe_bugs),
        "medium_bug_count": len(medium_bugs),
        "low_bug_count":    len(low_bugs),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Progress helpers
# ─────────────────────────────────────────────────────────────────────────────

def get_pipeline_progress(state: AgentState) -> dict[str, Any]:
    """Return a human-friendly progress summary from the current state.

    Args:
        state: Current pipeline state.

    Returns:
        Progress summary dict.
    """
    all_agents = ["requirements", "architect", "developer", "tester", "docs"]
    completed  = state.get("completed_agents", [])
    unique_done = len({a for a in completed if a in all_agents})
    pct = round(unique_done / len(all_agents) * 100, 1)

    return {
        "status":             state.get("pipeline_status", "unknown"),
        "current_agent":      state.get("current_agent", ""),
        "completed_agents":   completed,
        "progress_pct":       pct,
        "elapsed_seconds":    state.get("total_elapsed_seconds", 0.0),
        "revision_iteration": state.get("revision_iteration", 0),
        "max_iterations":     state.get("max_revision_iterations", MAX_REVISION_ITERATIONS),
        "severe_bug_count":   len(state.get("current_severe_bugs", [])),
        "total_bugs_found":   len(state.get("all_bug_reports", [])),
        "revision_history":   state.get("revision_history", []),
        "error":              state.get("error_message"),
    }


def validate_state_transition(
    previous_state: AgentState,
    current_state:  AgentState,
    expected_agent: str,
) -> list[str]:
    """Validate that a node produced the expected state mutation.

    Args:
        previous_state: State before the node ran.
        current_state:  State returned by the node.
        expected_agent: Name of the agent that should have run.

    Returns:
        List of validation error strings (empty list = valid).
    """
    errors: list[str] = []

    output_map: dict[str, str] = {
        "requirements": "requirements_document",
        "architect":    "architecture_document",
        "developer":    "generated_code_document",
        "tester":       "test_document",
        "docs":         "documentation_document",
    }

    if current_state.get("last_completed_agent") != expected_agent:
        errors.append(
            f"Expected last_completed_agent='{expected_agent}', "
            f"got '{current_state.get('last_completed_agent')}'"
        )

    output_key = output_map.get(expected_agent)
    if output_key and not current_state.get(output_key):
        errors.append(
            f"Agent '{expected_agent}' did not populate '{output_key}'."
        )

    return errors