"""
LangGraph node functions.

Each node wraps one agent. The wrapper handles:
  - Prerequisite validation
  - Agent lifecycle callbacks (start / end / error)
  - Timing
  - Bug classification (tester node)
  - Revision context building (tester node)
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from app.agents.architect_agent import ArchitectAgent
from app.agents.ba_agent        import BAAgent
from app.agents.developer_agent import DeveloperAgent
from app.agents.docs_agent      import DocsAgent
from app.agents.tester_agent    import TesterAgent
from app.api.websocket.connection_manager import manager as ws_manager
from app.orchestrator.callbacks import (
    on_agent_end,
    on_agent_error,
    on_agent_start,
    on_bugs_classified,
    on_revision_skipped,
    on_revision_triggered,
)
from app.orchestrator.state import (
    AgentState,
    classify_bugs,
    revision_limit_reached,
    should_revise,
)
from app.services.llm_service import build_llm
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Injected by generate_routes._run_pipeline_task at pipeline start.
# Allows nodes to update the HTTP poll endpoint with live progress.
_live_update_fn = None  # type: ignore[assignment]


def _now() -> str:
    """Return current UTC timestamp as ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


# ─────────────────────────────────────────────────────────────────────
# LLM factory with correct token limits per agent
# ─────────────────────────────────────────────────────────────────────

def _get_llm(temperature: float = 0.2, max_tokens: int = 8000) -> Any:
    """Return an LLM instance via the provider configured in .env.

    Args:
        temperature: Sampling temperature.
        max_tokens:  Token limit (default 8000 for Groq free tier).

    Returns:
        LangChain BaseChatModel instance.
    """
    return build_llm(temperature=temperature, max_tokens=max_tokens)


# ─────────────────────────────────────────────────────────────────────
# Prerequisite guard
# ─────────────────────────────────────────────────────────────────────

def _check_prerequisites(
    state:         AgentState,
    required_keys: list[str],
    agent_name:    str,
) -> dict[str, Any] | None:
    """Validate required state keys are non-empty.

    Args:
        state:         Current pipeline state.
        required_keys: Keys that must be present and truthy.
        agent_name:    Agent name for error messages.

    Returns:
        None if OK, or failure-state dict if prerequisites missing.
    """
    missing = [k for k in required_keys if not state.get(k)]
    if not missing:
        return None

    error_msg = (
        f"Node '{agent_name}' cannot run: "
        f"missing required state keys: {', '.join(missing)}"
    )
    logger.error(error_msg)
    return on_agent_error(dict(state), agent_name, error_msg)


# ─────────────────────────────────────────────────────────────────────
# Shared node wrapper
# ─────────────────────────────────────────────────────────────────────

def _node_wrapper(
    agent_name: str,
    state:      AgentState,
    run_fn:     Any,
) -> dict[str, Any]:
    """Execute an agent with lifecycle callbacks, timing, and WS broadcasts.

    Args:
        agent_name: Logical agent name.
        state:      Current shared pipeline state.
        run_fn:     Callable(state) -> dict[str, Any].

    Returns:
        Updated state dict.
    """
    project_id = state.get("project_id", "")
    # Retrieve the event loop captured in runner.py before the thread was spawned.
    # asyncio.get_running_loop() raises RuntimeError in ThreadPoolExecutor threads,
    # so we must pass the loop explicitly via state.
    ev_loop    = state.get("_event_loop", None)

    logger.info("Node entering: %s", agent_name)
    state_dict = on_agent_start(dict(state), agent_name)

    # ── Broadcast agent_start to all connected WS clients ────────────
    completed = list(state_dict.get("completed_agents", []))
    start_payload = {
        "event_type":       "agent_start",
        "project_id":       project_id,
        "agent":            agent_name,
        "timestamp":        _now(),
        "message":          f"{agent_name} started",
        "pipeline_status":  "running",
        "current_agent":    agent_name,
        "completed_agents": completed,
        "progress_pct":     round(len(completed) / 5 * 100),
    }
    ws_manager.broadcast_sync(project_id, start_payload, loop=ev_loop)
    # Also update the HTTP poll endpoint with live data
    if _live_update_fn:
        _live_update_fn(project_id, {
            "pipeline_status":  "running",
            "current_agent":    agent_name,
            "completed_agents": completed,
            "progress_pct":     round(len(completed) / 5 * 100),
        })

    t0 = time.perf_counter()
    try:
        result:  dict[str, Any] = run_fn(state_dict)
        elapsed = round(time.perf_counter() - t0, 2)
        result  = on_agent_end(
            result,
            agent_name,
            elapsed,
            _make_summary(agent_name, result),
        )
        logger.info("Node succeeded: %-15s  %.2fs", agent_name, elapsed)

        # ── Broadcast agent_end to all connected WS clients ──────────
        completed_after = list(result.get("completed_agents", []))
        end_payload = {
            "event_type":       "agent_end",
            "project_id":       project_id,
            "agent":            agent_name,
            "timestamp":        _now(),
            "message":          _make_summary(agent_name, result),
            "pipeline_status":  result.get("pipeline_status", "running"),
            "current_agent":    agent_name,
            "completed_agents": completed_after,
            "progress_pct":     round(len(completed_after) / 5 * 100),
            "elapsed_seconds":  elapsed,
        }
        ws_manager.broadcast_sync(project_id, end_payload, loop=ev_loop)
        # Also update the HTTP poll endpoint with live data
        if _live_update_fn:
            _live_update_fn(project_id, {
                "pipeline_status":  result.get("pipeline_status", "running"),
                "current_agent":    agent_name,
                "completed_agents": completed_after,
                "progress_pct":     round(len(completed_after) / 5 * 100),
            })

        return result

    except Exception as exc:
        logger.exception("Node error in %s: %s", agent_name, exc)
        err_state = on_agent_error(dict(state_dict), agent_name, str(exc))

        # ── Broadcast error ───────────────────────────────────────────
        ws_manager.broadcast_sync(project_id, {
            "event_type":      "agent_error",
            "project_id":      project_id,
            "agent":           agent_name,
            "timestamp":       _now(),
            "message":         f"{agent_name} failed: {exc}",
            "pipeline_status": "failed",
        }, loop=ev_loop)
        return err_state


def _make_summary(agent_name: str, state: dict[str, Any]) -> str:
    """Build a one-line completion summary for an agent."""
    summaries = {
        "requirements": (
            f"Requirements doc "
            f"({len(state.get('requirements_document', ''))} chars)"
        ),
        "architect": (
            f"Architecture doc "
            f"({len(state.get('architecture_document', ''))} chars)"
        ),
        "developer": (
            f"{len(state.get('generated_files', []))} files generated"
        ),
        "tester": (
            f"{len(state.get('test_files', []))} test files | "
            f"{len(state.get('potential_bugs', []))} bugs found"
        ),
        "docs": (
            f"{len(state.get('documentation_files', []))} documents"
        ),
    }
    return summaries.get(agent_name, f"{agent_name} completed")


# ─────────────────────────────────────────────────────────────────────
# Node 1: Requirements (BA Agent)
# ─────────────────────────────────────────────────────────────────────

def requirements_node(state: AgentState) -> dict[str, Any]:
    """LangGraph node: Business Analyst Agent.

    Args:
        state: Current shared pipeline state.

    Returns:
        Updated state with requirements outputs.
    """
    guard = _check_prerequisites(state, ["user_requirements"], "requirements")
    if guard is not None:
        return guard

    def _run(s: dict[str, Any]) -> dict[str, Any]:
        return BAAgent(
            llm=_get_llm(temperature=0.3, max_tokens=2500)
        ).run(s)

    return _node_wrapper("requirements", state, _run)


# ─────────────────────────────────────────────────────────────────────
# Node 2: Architect
# ─────────────────────────────────────────────────────────────────────

def architect_node(state: AgentState) -> dict[str, Any]:
    """LangGraph node: Software Architect Agent.

    Args:
        state: Current shared pipeline state.

    Returns:
        Updated state with architecture outputs.
    """
    guard = _check_prerequisites(
        state, ["requirements_document"], "architect"
    )
    if guard is not None:
        return guard

    def _run(s: dict[str, Any]) -> dict[str, Any]:
        return ArchitectAgent(
            llm=_get_llm(temperature=0.2, max_tokens=2500)
        ).run(s)

    return _node_wrapper("architect", state, _run)


# ─────────────────────────────────────────────────────────────────────
# Node 3: Developer
# ─────────────────────────────────────────────────────────────────────

def developer_node(state: AgentState) -> dict[str, Any]:
    """LangGraph node: Developer Agent — initial and revision passes.

    Args:
        state: Current shared pipeline state.

    Returns:
        Updated state with generated code outputs.
    """
    guard = _check_prerequisites(
        state,
        ["architecture_document", "requirements_document"],
        "developer",
    )
    if guard is not None:
        return guard

    iteration   = state.get("revision_iteration", 0)
    is_revision = iteration > 0

    logger.info(
        "Developer node: %s pass  iteration=%d",
        "REVISION" if is_revision else "initial",
        iteration,
    )

    def _run(s: dict[str, Any]) -> dict[str, Any]:
        # Use lower temperature for revision (precise bug fixes)
        temp = 0.05 if is_revision else 0.1

        # NVIDIA NIM hard-caps output at 4096 tokens.
        # File-by-file approach means each call generates exactly one file,
        # so 4096 tokens is the right limit — enough for any single file.
        agent  = DeveloperAgent(llm=_get_llm(temperature=temp, max_tokens=4096))
        result = agent.run(s)

        # Track revision notes
        if is_revision:
            notes = list(result.get("developer_revision_notes", []))
            notes.append(
                f"[Revision {iteration}] Addressed "
                f"{len(s.get('current_severe_bugs', []))} severe bugs."
            )
            result["developer_revision_notes"] = notes

        return result

    return _node_wrapper("developer", state, _run)


# ─────────────────────────────────────────────────────────────────────
# Node 4: Tester
# ─────────────────────────────────────────────────────────────────────

def tester_node(state: AgentState) -> dict[str, Any]:
    """LangGraph node: QA Tester Agent.

    Runs the tester, classifies bugs, and sets up the revision
    loop by calling the appropriate callbacks.

    Args:
        state: Current shared pipeline state.

    Returns:
        Updated state with test outputs and classified bug lists.
    """
    guard = _check_prerequisites(
        state, ["generated_code_document"], "tester"
    )
    if guard is not None:
        return guard

    def _run(s: dict[str, Any]) -> dict[str, Any]:
        return TesterAgent(
            llm=_get_llm(temperature=0.1, max_tokens=3500)
        ).run(s)

    result = _node_wrapper("tester", state, _run)

    # Don't proceed with bug classification if tester failed
    if result.get("pipeline_status") == "failed":
        return result

    # ── Classify bugs from tester output ─────────────────────────────
    raw_bugs             = result.get("potential_bugs", [])
    severe, medium, low  = classify_bugs(raw_bugs)

    # Assign stable IDs to bugs missing them
    existing_count = len(result.get("all_bug_reports", []))
    for i, bug in enumerate(severe + medium + low, start=existing_count + 1):
        bug.setdefault("id", f"BUG-{i:03d}")
        bug.setdefault("iteration", result.get("revision_iteration", 0))
        bug.setdefault("status", "open")

    # Update state with classified bugs
    result = on_bugs_classified(result, severe, medium, low)

    # ── Decide revision or proceed ────────────────────────────────────
    if should_revise(result):
        result = on_revision_triggered(result, severe)
    elif revision_limit_reached(result) and severe:
        result = on_revision_skipped(
            result,
            reason=(
                f"Revision cap ({result.get('max_revision_iterations', 3)}) "
                f"reached with {len(severe)} unresolved severe bug(s)."
            ),
        )
    else:
        logger.info(
            "Tester: no severe bugs — "
            "medium=%d  low=%d  routing to docs",
            len(medium), len(low),
        )

    return result


# ─────────────────────────────────────────────────────────────────────
# Node 5: Documentation
# ─────────────────────────────────────────────────────────────────────

def docs_node(state: AgentState) -> dict[str, Any]:
    """LangGraph node: Documentation Agent — final pipeline stage.

    Args:
        state: Current shared pipeline state.

    Returns:
        Updated state with documentation and pipeline_status='completed'.
    """
    guard = _check_prerequisites(
        state,
        ["architecture_document", "generated_code_document"],
        "docs",
    )
    if guard is not None:
        return guard

    def _run(s: dict[str, Any]) -> dict[str, Any]:
        return DocsAgent(
            llm=_get_llm(temperature=0.3, max_tokens=2500)
        ).run(s)

    return _node_wrapper("docs", state, _run)