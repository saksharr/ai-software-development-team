"""
LangGraph pipeline callbacks.

Called by nodes.py to update shared state with events,
bug classifications, and revision tracking.
All functions are pure — they take state and return a new state dict.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.orchestrator.state import (
    AgentState,
    BugReport,
    PipelineEvent,
    build_revision_context,
    build_revision_record,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _now() -> str:
    """Return current UTC timestamp as ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _append_event(
    state: dict[str, Any],
    event_type: str,
    agent: str,
    message: str,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a PipelineEvent to state['pipeline_events'].

    Args:
        state:      Current state dict (mutable copy).
        event_type: Short event type string (e.g. 'agent_start').
        agent:      Agent name the event belongs to.
        message:    Human-readable event description.
        data:       Optional extra data dict.

    Returns:
        Updated state dict.
    """
    event: PipelineEvent = {
        "event_type": event_type,
        "agent":      agent,
        "timestamp":  _now(),
        "message":    message,
        "data":       data or {},
    }
    events = list(state.get("pipeline_events", []))
    events.append(event)
    state["pipeline_events"] = events
    return state


# ─────────────────────────────────────────────────────────────────────────────
# Agent lifecycle callbacks
# ─────────────────────────────────────────────────────────────────────────────

def on_agent_start(
    state: dict[str, Any],
    agent_name: str,
) -> dict[str, Any]:
    """Called at the beginning of every node execution.

    Updates pipeline_status to 'running' and records an agent_start event.

    Args:
        state:      Current state dict.
        agent_name: Name of the agent starting.

    Returns:
        Updated state dict.
    """
    logger.info("[callback] on_agent_start: %s", agent_name)

    state["pipeline_status"] = "running"
    state["current_agent"]   = agent_name

    state = _append_event(
        state,
        event_type = "agent_start",
        agent      = agent_name,
        message    = f"{agent_name} started",
    )
    return state


def on_agent_end(
    state:      dict[str, Any],
    agent_name: str,
    elapsed:    float,
    summary:    str = "",
) -> dict[str, Any]:
    """Called at the successful end of every node execution.

    Args:
        state:      State dict returned by the agent.
        agent_name: Name of the agent that completed.
        elapsed:    Wall-clock seconds the agent took.
        summary:    One-line human-readable completion summary.

    Returns:
        Updated state dict.
    """
    logger.info("[callback] on_agent_end: %s  %.2fs", agent_name, elapsed)

    state["last_completed_agent"] = agent_name

    # Accumulate total elapsed time
    total = state.get("total_elapsed_seconds", 0.0)
    state["total_elapsed_seconds"] = round(total + elapsed, 2)

    state = _append_event(
        state,
        event_type = "agent_end",
        agent      = agent_name,
        message    = summary or f"{agent_name} completed in {elapsed}s",
        data       = {"elapsed_seconds": elapsed},
    )
    return state


def on_agent_error(
    state:      dict[str, Any],
    agent_name: str,
    error_msg:  str,
) -> dict[str, Any]:
    """Called when a node raises an unhandled exception.

    Marks pipeline as failed and records an error event.

    Args:
        state:      State dict at the time of failure.
        agent_name: Name of the agent that failed.
        error_msg:  String description of the error.

    Returns:
        Updated state dict with pipeline_status='failed'.
    """
    logger.error("[callback] on_agent_error: %s — %s", agent_name, error_msg)

    state["pipeline_status"] = "failed"
    state["error_message"]   = f"[{agent_name}] {error_msg}"
    state["current_agent"]   = agent_name

    state = _append_event(
        state,
        event_type = "agent_error",
        agent      = agent_name,
        message    = f"{agent_name} FAILED: {error_msg}",
        data       = {"error": error_msg},
    )
    return state


# ─────────────────────────────────────────────────────────────────────────────
# Bug classification callback
# ─────────────────────────────────────────────────────────────────────────────

def on_bugs_classified(
    state:       dict[str, Any],
    severe_bugs: list[BugReport],
    medium_bugs: list[BugReport],
    low_bugs:    list[BugReport],
) -> dict[str, Any]:
    """Update state with classified bug lists after tester runs.

    Appends new bugs to all_bug_reports and refreshes the
    current_*_bugs lists for the revision router.

    Args:
        state:       State dict returned by TesterAgent.
        severe_bugs: critical + high severity bugs.
        medium_bugs: medium severity bugs.
        low_bugs:    low severity bugs.

    Returns:
        Updated state dict.
    """
    # Append to master bug list (never replace — keep full history)
    all_bugs = list(state.get("all_bug_reports", []))
    new_bugs = severe_bugs + medium_bugs + low_bugs
    all_bugs.extend(new_bugs)

    state["all_bug_reports"]     = all_bugs
    state["current_severe_bugs"] = severe_bugs
    state["current_medium_bugs"] = medium_bugs
    state["current_low_bugs"]    = low_bugs

    total = len(severe_bugs) + len(medium_bugs) + len(low_bugs)
    logger.info(
        "[callback] on_bugs_classified: "
        "severe=%d  medium=%d  low=%d  total_ever=%d",
        len(severe_bugs), len(medium_bugs), len(low_bugs), len(all_bugs),
    )

    state = _append_event(
        state,
        event_type = "bugs_classified",
        agent      = "tester",
        message    = (
            f"Classified {total} bugs: "
            f"{len(severe_bugs)} severe, {len(medium_bugs)} medium, "
            f"{len(low_bugs)} low"
        ),
        data = {
            "severe": len(severe_bugs),
            "medium": len(medium_bugs),
            "low":    len(low_bugs),
            "total":  total,
        },
    )
    return state


# ─────────────────────────────────────────────────────────────────────────────
# Revision loop callbacks
# ─────────────────────────────────────────────────────────────────────────────

def on_revision_triggered(
    state:       dict[str, Any],
    severe_bugs: list[BugReport],
) -> dict[str, Any]:
    """Called when the tester router decides to trigger a developer revision.

    Increments revision_iteration, builds revision context for the
    developer agent, and records a revision record in history.

    Args:
        state:       Current state dict (after bug classification).
        severe_bugs: List of severe bugs triggering the revision.

    Returns:
        Updated state dict ready for the developer revision node.
    """
    # Increment BEFORE developer runs so developer sees correct iteration
    new_iteration = state.get("revision_iteration", 0) + 1
    state["revision_iteration"] = new_iteration

    reason = (
        f"{len(severe_bugs)} severe bug(s) detected "
        f"— triggering revision {new_iteration}"
    )
    state["revision_triggered_by"] = reason
    state["needs_revision"]        = True
    state["pipeline_status"]       = "revision"

    # Build the structured bug context for the developer agent prompt
    state["developer_revision_context"] = build_revision_context(state)

    # Append to revision history
    record  = build_revision_record(state)
    history = list(state.get("revision_history", []))
    history.append(record)
    state["revision_history"] = history

    logger.warning(
        "[callback] on_revision_triggered: "
        "iteration=%d  severe_bugs=%d",
        new_iteration, len(severe_bugs),
    )

    state = _append_event(
        state,
        event_type = "revision_triggered",
        agent      = "tester",
        message    = reason,
        data       = {
            "iteration":        new_iteration,
            "severe_bug_count": len(severe_bugs),
            "bugs":             [b.get("id", "") for b in severe_bugs],
        },
    )
    return state


def on_revision_skipped(
    state:  dict[str, Any],
    reason: str,
) -> dict[str, Any]:
    """Called when revision cap is reached despite remaining severe bugs.

    Args:
        state:  Current state dict.
        reason: Human-readable explanation for skipping revision.

    Returns:
        Updated state dict with needs_revision=False.
    """
    logger.warning("[callback] on_revision_skipped: %s", reason)

    state["needs_revision"]     = False
    state["pipeline_status"]    = "running"
    state["revision_triggered_by"] = reason

    state = _append_event(
        state,
        event_type = "revision_skipped",
        agent      = "tester",
        message    = f"Revision skipped: {reason}",
        data       = {"reason": reason},
    )
    return state