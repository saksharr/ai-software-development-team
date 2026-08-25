# app/workflow/nodes/architect_node.py

"""
LangGraph Node: Software Architect Agent

Node function that wraps the SoftwareArchitectAgent for LangGraph execution.

Node Responsibilities:
    1. Validate requirements artifact is present in state
    2. Update state: current_agent, pipeline_status
    3. Start timing record for this agent
    4. Instantiate and run SoftwareArchitectAgent
    5. Build ArchitectureArtifact from agent output
    6. Append structured logs and agent messages to state
    7. Update timestamps with actual execution data
    8. Return partial state dict for LangGraph merge
    9. Handle all errors — never let exceptions escape the node

Node Contract:
    Input:  PipelineState (full)
    Output: dict (partial state update — LangGraph merges into full state)

Error Handling:
    - Missing requirements → immediate failure (pre-condition not met)
    - Agent LLM errors    → retry handled by BaseAgent, then node fails
    - Parse/build errors  → fallback artifact preserves raw content
    - All failures        → pipeline_status → FAILED, error field set
"""

from __future__ import annotations

import logging
import os
import sys
import traceback
from typing import Any

from langchain_core.runnables import RunnableConfig

from backend.app.agents.roles.architect import SoftwareArchitectAgent
from backend.app.workflow.state import (
    AgentRole,
    ArtifactStatus,
    ArchitectureArtifact,
    LogLevel,
    PipelineState,
    PipelineStatus,
    make_agent_message,
    make_agent_timestamp,
    make_log_entry,
    finalize_agent_timestamp,
    create_pipeline_error,
    _now_iso,
)

logger = logging.getLogger(__name__)


async def architect_node(
    state : PipelineState,
    config: RunnableConfig,
) -> dict[str, Any]:
    """
    LangGraph node for the Software Architect Agent.

    Registered in the StateGraph as "architect_agent".
    Called after requirements_node completes successfully.

    Args:
        state : Full current PipelineState. Must have state["requirements"].
        config: LangGraph RunnableConfig with thread_id and api_key.

    Returns:
        dict: Partial state update merged by LangGraph into full state.
    """
    agent_role = AgentRole.ARCHITECT
    started_at = _now_iso()
    agent_ts   = make_agent_timestamp(
        iteration   = state["iteration_count"],
        tokens_used = 0,
    )

    logger.info(
        "=== architect_node START | project_id=%s | iteration=%d ===",
        state["project_id"],
        state["iteration_count"],
    )

    # ── Entry log ─────────────────────────────────────────────────────────────
    start_logs = [
        make_log_entry(
            agent   = agent_role.value,
            message = (
                "Software Architect Agent started. "
                "Reading requirements and designing system architecture."
            ),
            level   = LogLevel.INFO,
            phase   = agent_role.value,
            details = {
                "project_id"    : state["project_id"],
                "iteration"     : state["iteration_count"],
                "has_reqs"      : state.get("requirements") is not None,
                "fr_count"      : len(
                    state.get("requirements", {}).get(
                        "functional_requirements", []
                    )
                ) if state.get("requirements") else 0,
            },
        )
    ]

    # ── Pre-condition: requirements must exist ────────────────────────────────
    requirements = state.get("requirements")
    if not requirements:
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = "PreConditionError",
            error_message = (
                "Cannot run Architect Agent: "
                "RequirementsArtifact is missing from state. "
                "The Requirements Analyst Agent must complete first."
            ),
            is_retryable  = False,
        )
        return _build_failure_return(
            state    = state,
            error    = error,
            logs     = start_logs,
            agent_ts = agent_ts,
        )

    # ── Retrieve configuration ────────────────────────────────────────────────
    pipeline_config = state["config"]
    configurable    = config.get("configurable", {}) if config else {}

    api_key     = configurable.get("openai_api_key", "")
    model_name  = pipeline_config.get("model_name", "gpt-4o")
    temperature = pipeline_config.get("temperature", 0.3)
    max_tokens  = pipeline_config.get("max_tokens", 4096)

    if not api_key:
        api_key = os.getenv("OPENAI_API_KEY", "")

    if not api_key:
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = "ConfigurationError",
            error_message = "OpenAI API key not found in config or environment.",
            is_retryable  = False,
        )
        return _build_failure_return(state, error, start_logs, agent_ts)

    # ── Instantiate agent ─────────────────────────────────────────────────────
    agent = SoftwareArchitectAgent(
        api_key     = api_key,
        model_name  = model_name,
        temperature = temperature,
        max_tokens  = max_tokens,
    )

    # ── Execute agent ─────────────────────────────────────────────────────────
    try:
        agent_output = await agent.run(state)

    except Exception as e:
        logger.exception("Unexpected error running SoftwareArchitectAgent: %s", e)
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = type(e).__name__,
            error_message = str(e),
            traceback     = _capture_traceback(),
            is_retryable  = True,
        )
        return _build_failure_return(state, error, start_logs, agent_ts)

    # ── Handle agent failure ──────────────────────────────────────────────────
    if not agent_output.success:
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = "AgentExecutionError",
            error_message = agent_output.error or "Agent returned failure status.",
            is_retryable  = True,
        )
        return _build_failure_return(state, error, start_logs, agent_ts)

    # ── Build ArchitectureArtifact ────────────────────────────────────────────
    try:
        artifact = agent.build_artifact(
            document   = agent_output.content,
            raw_output = agent_output.content,
            started_at = started_at,
            version    = 1,
        )
    except Exception as e:
        logger.exception("Failed to build ArchitectureArtifact: %s", e)
        artifact = _build_fallback_artifact(
            content    = agent_output.content,
            started_at = started_at,
        )

    # ── Finalize timing ───────────────────────────────────────────────────────
    final_ts = finalize_agent_timestamp(
        timestamp   = agent_ts,
        tokens_used = agent_output.tokens_used,
    )
    updated_timestamps = _update_timestamps(
        state       = state,
        role_value  = agent_role.value,
        final_ts    = final_ts,
        tokens_used = agent_output.tokens_used,
    )

    # ── Build completion logs ─────────────────────────────────────────────────
    completion_logs = [
        make_log_entry(
            agent   = agent_role.value,
            message = (
                f"Architecture design complete. "
                f"Style: {artifact['tech_stack'].get('framework', 'N/A')}. "
                f"Components: {len(artifact['components'])}. "
                f"Patterns: {len(artifact['design_patterns'])}."
            ),
            level   = LogLevel.INFO,
            phase   = agent_role.value,
            details = {
                "component_count"  : len(artifact["components"]),
                "tech_stack"       : artifact["tech_stack"],
                "design_patterns"  : artifact["design_patterns"],
                "security_notes"   : len(artifact["security_notes"]),
                "scalability_notes": len(artifact["scalability_notes"]),
                "data_models"      : len(artifact["data_models"]),
                "tokens_used"      : agent_output.tokens_used,
                "duration_sec"     : agent_output.duration_sec,
                "attempt"          : agent_output.attempt,
                "document_length"  : len(artifact["raw_content"]),
            },
        )
    ]

    # ── Build agent message ───────────────────────────────────────────────────
    agent_message = make_agent_message(
        role      = agent_role.value,
        content   = _build_completion_summary(artifact),
        iteration = state["iteration_count"],
    )

    logger.info(
        "=== architect_node COMPLETE | project_id=%s | tokens=%d | duration=%.2fs ===",
        state["project_id"],
        agent_output.tokens_used,
        agent_output.duration_sec,
    )

    # ── Return partial state update ───────────────────────────────────────────
    return {
        "architecture"   : artifact,
        "current_agent"  : agent_role,
        "pipeline_status": PipelineStatus.IN_PROGRESS,
        "error"          : None,
        "agent_messages" : [agent_message],
        "logs"           : start_logs + completion_logs,
        "timestamps"     : updated_timestamps,
    }


# ─────────────────────────────────────────────────────────────────────────────
# NODE HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def _build_failure_return(
    state   : PipelineState,
    error   : dict,
    logs    : list,
    agent_ts: dict,
) -> dict[str, Any]:
    """
    Builds a consistent failure return dict for all error cases.

    Finalizes the timestamp (for duration tracking even on failure),
    appends an error log, and returns a state update that sets
    pipeline_status to FAILED.

    Args:
        state   : Current pipeline state.
        error   : PipelineError TypedDict.
        logs    : Log entries accumulated before failure.
        agent_ts: AgentTimestamp started at node entry.

    Returns:
        Partial state dict marking the pipeline as failed.
    """
    error_log = make_log_entry(
        agent   = AgentRole.ARCHITECT.value,
        message = f"Software Architect Agent FAILED: {error['error_message']}",
        level   = LogLevel.CRITICAL,
        phase   = AgentRole.ARCHITECT.value,
        details = {
            "error_type"   : error["error_type"],
            "is_retryable" : error["is_retryable"],
        },
    )

    final_ts = finalize_agent_timestamp(agent_ts, tokens_used=0)
    updated_timestamps = _update_timestamps(
        state       = state,
        role_value  = AgentRole.ARCHITECT.value,
        final_ts    = final_ts,
        tokens_used = 0,
    )

    return {
        "current_agent"  : AgentRole.ARCHITECT,
        "pipeline_status": PipelineStatus.FAILED,
        "error"          : error,
        "logs"           : logs + [error_log],
        "agent_messages" : [
            make_agent_message(
                role      = AgentRole.ARCHITECT.value,
                content   = f"FAILED: {error['error_message']}",
                iteration = state["iteration_count"],
            )
        ],
        "timestamps"     : updated_timestamps,
    }


def _build_fallback_artifact(
    content   : str,
    started_at: str,
) -> ArchitectureArtifact:
    """
    Builds a minimal ArchitectureArtifact when structured parsing fails.

    Preserves raw LLM output so it is never lost.
    All structured fields are set to safe empty defaults.

    Args:
        content   : Raw or parsed document string.
        started_at: ISO timestamp when agent started.

    Returns:
        ArchitectureArtifact with raw_content preserved, other fields empty.
    """
    logger.warning(
        "Building fallback ArchitectureArtifact with empty structured fields."
    )

    return ArchitectureArtifact(
        raw_content       = content,
        overview          = "Architecture overview unavailable — see raw_content.",
        components        = [],
        tech_stack        = {},
        design_patterns   = [],
        api_design        = "API design details in raw_content.",
        data_models       = [],
        security_notes    = [],
        scalability_notes = [],
        status            = ArtifactStatus.COMPLETE,
        version           = 1,
        agent_role        = AgentRole.ARCHITECT,
        created_at        = started_at,
        completed_at      = _now_iso(),
    )


def _update_timestamps(
    state      : PipelineState,
    role_value : str,
    final_ts   : dict,
    tokens_used: int,
) -> dict:
    """
    Returns an updated copy of state["timestamps"] with architect timing.

    Creates a new dict (does not mutate state) to comply with LangGraph's
    immutability expectations.

    Args:
        state      : Current pipeline state.
        role_value : AgentRole.value string (dict key for agent_timings).
        final_ts   : Finalized AgentTimestamp for this execution.
        tokens_used: Tokens used by this invocation.

    Returns:
        Updated PipelineTimestamps dict.
    """
    existing      = state["timestamps"]
    agent_timings = {k: list(v) for k, v in existing["agent_timings"].items()}

    if role_value not in agent_timings:
        agent_timings[role_value] = []
    agent_timings[role_value].append(final_ts)

    return {
        **existing,
        "total_tokens_used": existing["total_tokens_used"] + tokens_used,
        "agent_timings"    : agent_timings,
    }


def _build_completion_summary(artifact: ArchitectureArtifact) -> str:
    """
    Builds a concise summary string for the AgentMessage.

    This summary is read by downstream agents (Developer, Tester,
    Documenter) as conversation context to understand what was designed.

    Args:
        artifact: The completed ArchitectureArtifact.

    Returns:
        Multi-line summary string.
    """
    stack   = artifact["tech_stack"]
    comps   = artifact["components"]
    patterns = artifact["design_patterns"]

    framework = stack.get("framework", "N/A")
    database  = stack.get("database", "N/A")
    auth      = stack.get("auth", "N/A")

    comp_names = ", ".join(c["name"] for c in comps[:5])
    if len(comps) > 5:
        comp_names += f" (+ {len(comps) - 5} more)"

    pattern_names = ", ".join(patterns[:4]) if patterns else "None specified"

    return (
        f"Architecture design complete.\n"
        f"- Architecture Style: Modular Monolith\n"
        f"- Framework: {framework}\n"
        f"- Database: {database}\n"
        f"- Auth: {auth}\n"
        f"- System Components ({len(comps)}): {comp_names}\n"
        f"- Design Patterns: {pattern_names}\n"
        f"- Data Models: {len(artifact['data_models'])} tables defined\n"
        f"- Security Notes: {len(artifact['security_notes'])} mechanisms\n"
        f"The architecture document is ready for the Developer Agent."
    )


def _capture_traceback() -> str:
    """
    Captures the current exception traceback as a string.
    Returns empty string if no active exception.
    """
    exc_type, exc_value, exc_tb = sys.exc_info()
    if exc_type is None:
        return ""
    return "".join(traceback.format_exception(exc_type, exc_value, exc_tb))