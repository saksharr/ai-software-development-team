"""
LangGraph conditional edge routing.

Complete routing logic for all pipeline edges including the
tester → developer revision loop with iteration cap enforcement.

Routing table
─────────────
  Source        │ Condition                         │ Target
  ──────────────┼───────────────────────────────────┼───────────────
  requirements  │ has requirements_document          │ architect
                │ otherwise                          │ END
  ──────────────┼───────────────────────────────────┼───────────────
  architect     │ has architecture_document          │ developer
                │ otherwise                          │ END
  ──────────────┼───────────────────────────────────┼───────────────
  developer     │ has generated_code_document        │ tester
                │ otherwise                          │ END
  ──────────────┼───────────────────────────────────┼───────────────
  tester        │ severe bugs AND under limit        │ developer  ←┐
                │ no severe bugs OR limit reached    │ docs         │
                │ pipeline failed                    │ END          │
  ──────────────┼───────────────────────────────────┼─────────────┘
  docs          │ always                             │ END
"""

from __future__ import annotations

from langgraph.graph import END

from app.orchestrator.state import (
    AgentState,
    MAX_REVISION_ITERATIONS,
    SEVERE_BUG_SEVERITIES,
    classify_bugs,
    has_severe_bugs,
    revision_limit_reached,
    should_revise,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Private helpers
# ─────────────────────────────────────────────────────────────────────────────

def _failed(state: AgentState) -> bool:
    """Return True if the pipeline is in a failed state.

    Args:
        state: Current pipeline state.

    Returns:
        True when pipeline_status == 'failed'.
    """
    return state.get("pipeline_status") == "failed"


def _log(source: str, target: str, reason: str = "") -> None:
    """Emit a structured one-line routing log entry.

    Args:
        source: Name of the node just completed.
        target: Name of the next node (or 'END').
        reason: Optional human-readable routing justification.
    """
    suffix = f"  ← {reason}" if reason else ""
    logger.info(
        "ROUTE  %-15s  →  %-15s%s",
        source.upper(),
        target.upper() if target != END else "END",
        suffix,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Edge 1: requirements → architect | END
# ─────────────────────────────────────────────────────────────────────────────

def route_after_requirements(state: AgentState) -> str:
    """Route after the Requirements Agent.

    Args:
        state: Current pipeline state.

    Returns:
        'architect' on success, END on failure.
    """
    if _failed(state):
        _log("requirements", END, "pipeline failed")
        return END

    doc = state.get("requirements_document", "").strip()
    if not doc:
        _log("requirements", END, "requirements_document is empty")
        return END

    _log("requirements", "architect", f"{len(doc)} chars produced")
    return "architect"


# ─────────────────────────────────────────────────────────────────────────────
# Edge 2: architect → developer | END
# ─────────────────────────────────────────────────────────────────────────────

def route_after_architect(state: AgentState) -> str:
    """Route after the Architect Agent.

    Args:
        state: Current pipeline state.

    Returns:
        'developer' on success, END on failure.
    """
    if _failed(state):
        _log("architect", END, "pipeline failed")
        return END

    doc = state.get("architecture_document", "").strip()
    if not doc:
        _log("architect", END, "architecture_document is empty")
        return END

    _log("architect", "developer", f"{len(doc)} chars produced")
    return "developer"


# ─────────────────────────────────────────────────────────────────────────────
# Edge 3: developer → tester | END
# ─────────────────────────────────────────────────────────────────────────────

def route_after_developer(state: AgentState) -> str:
    """Route after the Developer Agent (initial pass or revision pass).

    Args:
        state: Current pipeline state.

    Returns:
        'tester' on success, END on failure.
    """
    if _failed(state):
        _log("developer", END, "pipeline failed")
        return END

    doc = state.get("generated_code_document", "").strip()
    if not doc:
        _log("developer", END, "generated_code_document is empty")
        return END

    iteration  = state.get("revision_iteration", 0)
    file_count = len(state.get("generated_files", []))
    _log(
        "developer",
        "tester",
        f"iteration={iteration}  files={file_count}",
    )
    return "tester"


# ─────────────────────────────────────────────────────────────────────────────
# Edge 4: tester → developer | docs | END   ← THE REVISION ROUTER
# ─────────────────────────────────────────────────────────────────────────────

def route_after_tester(state: AgentState) -> str:
    """Route after the Tester Agent — the core of the revision loop.

    Decision tree (evaluated top-to-bottom, first match wins):

    1. pipeline_status == 'failed'
           → END  (fatal error during testing)

    2. revision_iteration >= max_revision_iterations
           → 'docs'  (cap reached, proceed regardless of bug count)

    3. current_severe_bugs is non-empty
           → 'developer'  (trigger revision loop)

    4. no severe bugs (or all fixed)
           → 'docs'  (clean pass, move on)

    Args:
        state: Current pipeline state after the Tester Agent has run.
               The tester node is responsible for populating:
                 • current_severe_bugs
                 • current_medium_bugs
                 • current_low_bugs
                 • all_bug_reports  (appended)
               before returning.

    Returns:
        One of: 'developer', 'docs', or END.
    """
    # ── Guard: fatal failure ──────────────────────────────────────────
    if _failed(state):
        _log("tester", END, "pipeline failed during testing")
        return END

    iteration    = state.get("revision_iteration", 0)
    max_iters    = state.get("max_revision_iterations", MAX_REVISION_ITERATIONS)
    severe_bugs  = state.get("current_severe_bugs", [])
    medium_bugs  = state.get("current_medium_bugs", [])
    low_bugs     = state.get("current_low_bugs",    [])
    total_bugs   = len(severe_bugs) + len(medium_bugs) + len(low_bugs)

    # ── Guard: iteration cap ──────────────────────────────────────────
    if revision_limit_reached(state):
        reason = (
            f"revision cap reached ({iteration}/{max_iters}) — "
            f"proceeding with {len(severe_bugs)} unresolved severe bugs"
        )
        logger.warning(
            "Revision iteration cap (%d) reached.  "
            "%d severe bug(s) remain unresolved.  Routing to docs.",
            max_iters,
            len(severe_bugs),
        )
        _log("tester", "docs", reason)
        return "docs"

    # ── Path A: severe bugs found → trigger revision ──────────────────
    if severe_bugs:
        critical_count = sum(
            1 for b in severe_bugs
            if str(b.get("severity", "")).lower() == "critical"
        )
        high_count = len(severe_bugs) - critical_count

        reason = (
            f"iteration={iteration}/{max_iters}  "
            f"critical={critical_count}  high={high_count}  "
            f"medium={len(medium_bugs)}  low={len(low_bugs)}  "
            f"→ routing back to developer for revision"
        )
        logger.warning(
            "Severe bugs detected: %d critical, %d high.  "
            "Routing back to developer (iteration %d/%d).",
            critical_count,
            high_count,
            iteration,
            max_iters,
        )
        _log("tester", "developer", reason)
        return "developer"

    # ── Path B: no severe bugs → proceed to documentation ────────────
    reason = (
        f"no severe bugs — "
        f"medium={len(medium_bugs)}  low={len(low_bugs)}  "
        f"total_bugs={total_bugs}  iteration={iteration}"
    )
    logger.info(
        "No severe bugs after iteration %d.  Routing to docs.",
        iteration,
    )
    _log("tester", "docs", reason)
    return "docs"


# ─────────────────────────────────────────────────────────────────────────────
# Edge 5: docs → END (terminal, always)
# ─────────────────────────────────────────────────────────────────────────────

def route_after_docs(state: AgentState) -> str:
    """Route after the Documentation Agent — always terminates.

    Args:
        state: Current pipeline state.

    Returns:
        END sentinel always.
    """
    if _failed(state):
        _log("docs", END, "pipeline failed during documentation")
    else:
        doc_count = len(state.get("documentation_files", []))
        total_iters = state.get("revision_iteration", 0)
        _log(
            "docs",
            END,
            f"{doc_count} documents generated  "
            f"revision_iterations={total_iters}  ✓ pipeline complete",
        )
    return END