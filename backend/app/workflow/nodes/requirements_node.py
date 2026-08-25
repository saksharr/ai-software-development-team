# app/workflow/nodes/requirements_node.py

"""
LangGraph Node: Requirements Analyst

This module defines the requirements_node function that LangGraph calls
when executing the requirements analysis step of the pipeline.

Node Responsibilities:
    1. Update pipeline state: current_agent, pipeline_status
    2. Start timing record for this agent
    3. Instantiate and run RequirementsAnalystAgent
    4. Build RequirementsArtifact from agent output
    5. Append structured logs and agent messages to state
    6. Update timestamps with actual execution duration
    7. Return partial state dict (LangGraph merges this)
    8. Handle errors gracefully — never let exceptions escape the node

Node Contract:
    Input:  PipelineState (full)
    Output: dict (partial state update — LangGraph merges into full state)

Error Handling:
    - Agent errors → logged, error field set, pipeline_status → FAILED
    - Parse errors → retried by BaseAgent, then fail if all retries exhausted
    - State update errors → logged, safe partial return
"""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.runnables import RunnableConfig

from backend.app.agents.roles.requirements_analyst import RequirementsAnalystAgent
from backend.app.workflow.state import (
    ArtifactStatus,
    LogLevel,
    PipelineError,
    PipelineState,
    PipelineStatus,
    AgentRole,
    RequirementsArtifact,
    make_log_entry,
    make_agent_message,
    make_agent_timestamp,
    finalize_agent_timestamp,
    create_pipeline_error,
    _now_iso,
)

logger = logging.getLogger(__name__)


async def requirements_node(
    state : PipelineState,
    config: RunnableConfig,
) -> dict[str, Any]:
    """
    LangGraph node for the Requirements Analyst Agent.

    This function is registered as a node in the StateGraph and is
    called by LangGraph during graph execution.

    The function returns a PARTIAL state dict. LangGraph performs a
    shallow merge: list fields with operator.add are concatenated,
    other fields are overwritten with the returned value.

    Args:
        state : Full current PipelineState.
        config: LangGraph RunnableConfig (contains thread_id, callbacks, etc.)

    Returns:
        dict: Partial state update. Contains ONLY the fields being changed.
              LangGraph merges this into the full state.
    """
    agent_role  = AgentRole.REQUIREMENTS
    started_at  = _now_iso()
    agent_ts    = make_agent_timestamp(
        iteration   = state["iteration_count"],
        tokens_used = 0,
    )

    logger.info(
        "=== requirements_node START | project_id=%s | iteration=%d ===",
        state["project_id"],
        state["iteration_count"],
    )

    # ── Build initial state update (agent starting) ───────────────────────────
    # This is returned immediately if we fail during setup
    start_logs = [
        make_log_entry(
            agent   = agent_role.value,
            message = "Requirements Analyst Agent started. Analyzing problem statement.",
            level   = LogLevel.INFO,
            phase   = agent_role.value,
            details = {
                "project_id"               : state["project_id"],
                "problem_statement_length" : len(state.get("problem_statement", "")),
                "iteration"                : state["iteration_count"],
            },
        )
    ]

    # ── Retrieve configuration from state ────────────────────────────────────
    pipeline_config = state["config"]
    configurable    = config.get("configurable", {}) if config else {}

    api_key    = configurable.get("openai_api_key", "")
    model_name = pipeline_config.get("model_name", "gpt-4o")
    temperature = pipeline_config.get("temperature", 0.3)
    max_tokens = pipeline_config.get("max_tokens", 4096)

    if not api_key:
        # Try getting from environment as fallback
        import os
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
    agent = RequirementsAnalystAgent(
        api_key     = api_key,
        model_name  = model_name,
        temperature = temperature,
        max_tokens  = max_tokens,
    )

    # ── Execute agent ─────────────────────────────────────────────────────────
    try:
        agent_output = await agent.run(state)

    except Exception as e:
        logger.exception("Unexpected error running RequirementsAnalystAgent: %s", e)
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = type(e).__name__,
            error_message = str(e),
            traceback     = _get_traceback(),
            is_retryable  = True,
        )
        return _build_failure_return(state, error, start_logs, agent_ts)

    # ── Handle failed agent output ────────────────────────────────────────────
    if not agent_output.success:
        error = create_pipeline_error(
            agent         = agent_role.value,
            error_type    = "AgentExecutionError",
            error_message = agent_output.error or "Agent returned failure status.",
            is_retryable  = True,
        )
        return _build_failure_return(state, error, start_logs, agent_ts)

    # ── Build RequirementsArtifact from agent output ──────────────────────────
    try:
        artifact = agent.build_artifact(
            document   = agent_output.content,
            raw_output = agent_output.content,
            started_at = started_at,
            version    = 1,
        )
    except Exception as e:
        logger.exception("Failed to build RequirementsArtifact: %s", e)
        # Build a minimal artifact with raw content to not lose the output
        artifact = _build_fallback_artifact(
            content    = agent_output.content,
            started_at = started_at,
        )

    # ── Finalize timing record ────────────────────────────────────────────────
    final_ts = finalize_agent_timestamp(
        timestamp   = agent_ts,
        tokens_used = agent_output.tokens_used,
    )

    # ── Update timestamps in state ────────────────────────────────────────────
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
                f"Requirements analysis complete. "
                f"Extracted {len(artifact['functional_requirements'])} functional "
                f"and {len(artifact['non_functional_requirements'])} non-functional requirements. "
                f"Identified {len(artifact['actors'])} actors."
            ),
            level   = LogLevel.INFO,
            phase   = agent_role.value,
            details = {
                "fr_count"         : len(artifact["functional_requirements"]),
                "nfr_count"        : len(artifact["non_functional_requirements"]),
                "actor_count"      : len(artifact["actors"]),
                "use_case_count"   : len(artifact["use_cases"]),
                "constraint_count" : len(artifact["constraints"]),
                "assumption_count" : len(artifact["assumptions"]),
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
        "=== requirements_node COMPLETE | project_id=%s | tokens=%d | duration=%.2fs ===",
        state["project_id"],
        agent_output.tokens_used,
        agent_output.duration_sec,
    )

    # ── Return partial state update ───────────────────────────────────────────
    # LangGraph merges this dict into the full PipelineState.
    # List fields (logs, agent_messages) are concatenated via operator.add.
    # All other fields overwrite the previous value.
    return {
        # Artifact output
        "requirements"   : artifact,

        # Control flow
        "current_agent"  : agent_role,
        "pipeline_status": PipelineStatus.IN_PROGRESS,
        "error"          : None,

        # Communication (APPENDED via operator.add)
        "agent_messages" : [agent_message],

        # Observability (APPENDED via operator.add)
        "logs"           : start_logs + completion_logs,

        # Timing
        "timestamps"     : updated_timestamps,
    }


# ─────────────────────────────────────────────────────────────────────────────
# NODE HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────


def _build_failure_return(
    state   : PipelineState,
    error   : PipelineError,
    logs    : list,
    agent_ts: dict,
) -> dict[str, Any]:
    """
    Builds a consistent failure return dict for error cases.

    Called when the agent fails after all retries. Sets pipeline_status
    to FAILED and records the error for downstream handling.

    Args:
        state   : Current pipeline state.
        error   : PipelineError TypedDict describing the failure.
        logs    : Log entries accumulated before failure.
        agent_ts: AgentTimestamp started at node entry.

    Returns:
        Partial state dict that marks the pipeline as failed.
    """
    error_log = make_log_entry(
        agent   = AgentRole.REQUIREMENTS.value,
        message = f"Requirements Analyst Agent FAILED: {error['error_message']}",
        level   = LogLevel.CRITICAL,
        phase   = AgentRole.REQUIREMENTS.value,
        details = {
            "error_type"   : error["error_type"],
            "is_retryable" : error["is_retryable"],
        },
    )

    # Finalize timestamp even on failure (for duration tracking)
    final_ts = finalize_agent_timestamp(agent_ts, tokens_used=0)
    updated_timestamps = _update_timestamps(
        state       = state,
        role_value  = AgentRole.REQUIREMENTS.value,
        final_ts    = final_ts,
        tokens_used = 0,
    )

    return {
        "current_agent"  : AgentRole.REQUIREMENTS,
        "pipeline_status": PipelineStatus.FAILED,
        "error"          : error,
        "logs"           : logs + [error_log],
        "agent_messages" : [
            make_agent_message(
                role      = AgentRole.REQUIREMENTS.value,
                content   = f"FAILED: {error['error_message']}",
                iteration = state["iteration_count"],
            )
        ],
        "timestamps"     : updated_timestamps,
    }


def _build_fallback_artifact(
    content   : str,
    started_at: str,
) -> RequirementsArtifact:
    """
    Builds a minimal RequirementsArtifact when structured parsing fails.

    Preserves the raw LLM output even if all regex parsing fails.
    The document is still useful for human review.

    Args:
        content   : Raw LLM output (or parsed document string).
        started_at: ISO timestamp when agent started.

    Returns:
        RequirementsArtifact with raw_content preserved, lists empty.
    """
    logger.warning("Building fallback RequirementsArtifact with empty structured fields.")

    return RequirementsArtifact(
        raw_content                  = content,
        functional_requirements      = [],
        non_functional_requirements  = [],
        actors                       = [],
        use_cases                    = [],
        constraints                  = [],
        assumptions                  = [],
        status                       = ArtifactStatus.COMPLETE,
        version                      = 1,
        agent_role                   = AgentRole.REQUIREMENTS,
        created_at                   = started_at,
        completed_at                 = _now_iso(),
    )


def _update_timestamps(
    state      : PipelineState,
    role_value : str,
    final_ts   : dict,
    tokens_used: int,
) -> dict:
    """
    Returns an updated copy of state["timestamps"] with this agent's timing.

    Creates a new dict (does not mutate state) to comply with LangGraph's
    immutability expectations.

    Args:
        state      : Current pipeline state (for reading existing timestamps).
        role_value : AgentRole.value string (dict key for agent_timings).
        final_ts   : Finalized AgentTimestamp for this execution.
        tokens_used: Tokens used by this agent invocation.

    Returns:
        Updated PipelineTimestamps dict.
    """
    existing = state["timestamps"]

    # Deep copy agent_timings to avoid mutating state
    agent_timings = {k: list(v) for k, v in existing["agent_timings"].items()}

    # Append this agent's timing record (supports multiple runs)
    if role_value not in agent_timings:
        agent_timings[role_value] = []
    agent_timings[role_value].append(final_ts)

    return {
        **existing,
        "total_tokens_used" : existing["total_tokens_used"] + tokens_used,
        "agent_timings"     : agent_timings,
    }


def _build_completion_summary(artifact: RequirementsArtifact) -> str:
    """
    Builds a concise summary string for the AgentMessage.

    This summary is stored in agent_messages and read by subsequent
    agents as conversation context.

    Args:
        artifact: The completed RequirementsArtifact.

    Returns:
        Multi-line summary string.
    """
    fr_count   = len(artifact["functional_requirements"])
    nfr_count  = len(artifact["non_functional_requirements"])
    actors     = ", ".join(artifact["actors"][:5]) or "not identified"

    # Count must-have requirements
    must_have = sum(
        1 for fr in artifact["functional_requirements"]
        if fr.get("priority") == "must_have"
    )

    return (
        f"Requirements analysis complete.\n"
        f"- Functional Requirements: {fr_count} "
        f"({must_have} Must Have)\n"
        f"- Non-Functional Requirements: {nfr_count}\n"
        f"- System Actors: {actors}\n"
        f"- Use Cases: {len(artifact['use_cases'])}\n"
        f"- Constraints: {len(artifact['constraints'])}\n"
        f"- Assumptions: {len(artifact['assumptions'])}\n"
        f"The SRS document is ready for the Architecture Agent."
    )


def _get_traceback() -> str:
    """
    Captures the current exception traceback as a string.
    Returns empty string if no exception is active.
    """
    import traceback
    import sys

    exc_type, exc_value, exc_tb = sys.exc_info()
    if exc_type is None:
        return ""

    return "".join(traceback.format_exception(exc_type, exc_value, exc_tb))