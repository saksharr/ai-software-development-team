# app/workflow/graph.py

"""
LangGraph StateGraph construction for the AI Software Development Team pipeline.

Registers all nodes and defines the sequential execution flow.
Conditional edges handle the review-revision loop (added in later agents).
"""

from __future__ import annotations

import logging
from typing import Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from backend.app.workflow.nodes.architect_node import architect_node
from backend.app.workflow.nodes.requirements_node import requirements_node
from backend.app.workflow.state import PipelineState, PipelineStatus

logger = logging.getLogger(__name__)


def _should_continue_after_node(state: PipelineState) -> str:
    """
    Generic edge function that checks for pipeline failure after any node.

    If pipeline_status is FAILED (an error occurred in the last node),
    route to END immediately. Otherwise continue to the next node.

    This is attached as a conditional edge after every node except the last.

    Args:
        state: Current pipeline state after a node has run.

    Returns:
        "continue" if pipeline is healthy, "end" if pipeline failed.
    """
    if state.get("pipeline_status") == PipelineStatus.FAILED:
        logger.warning(
            "Pipeline FAILED after node '%s'. Routing to END.",
            state.get("current_agent"),
        )
        return "end"
    return "continue"


def build_graph() -> StateGraph:
    """
    Constructs the LangGraph StateGraph.

    Current pipeline topology (sequential with failure short-circuit):

        START
          │
          ▼
        requirements_agent ──(failed)──▶ END
          │ (success)
          ▼
        architect_agent ──(failed)──▶ END
          │ (success)
          ▼
        END   ← (developer, tester, reviewer, documenter added here later)

    Returns:
        StateGraph: Constructed but not compiled graph.
    """
    graph = StateGraph(PipelineState)

    # ── Register all nodes ────────────────────────────────────────────────────
    graph.add_node("requirements_agent", requirements_node)
    graph.add_node("architect_agent",    architect_node)
    # Future registrations:
    # graph.add_node("developer_agent",  developer_node)
    # graph.add_node("tester_agent",     tester_node)
    # graph.add_node("reviewer_agent",   reviewer_node)
    # graph.add_node("documenter_agent", documenter_node)

    # ── Entry point ───────────────────────────────────────────────────────────
    graph.add_edge(START, "requirements_agent")

    # ── Conditional edge after requirements_agent ─────────────────────────────
    # If requirements failed → END immediately
    # If requirements succeeded → proceed to architect
    graph.add_conditional_edges(
        "requirements_agent",
        _should_continue_after_node,
        {
            "continue" : "architect_agent",
            "end"      : END,
        },
    )

    # ── Conditional edge after architect_agent ────────────────────────────────
    # If architect failed → END immediately
    # If architect succeeded → proceed to next agent (developer when added)
    graph.add_conditional_edges(
        "architect_agent",
        _should_continue_after_node,
        {
            "continue" : END,   # Temporary: developer_agent when implemented
            "end"      : END,
        },
    )

    return graph


def get_compiled_graph(checkpointer=None):
    """
    Compiles the StateGraph with an optional checkpointer.

    Args:
        checkpointer: LangGraph checkpointer.
                      Defaults to MemorySaver for development.

    Returns:
        CompiledStateGraph ready for ainvoke() / astream() calls.
    """
    graph = build_graph()
    saver = checkpointer or MemorySaver()
    compiled = graph.compile(checkpointer=saver)

    logger.info("LangGraph compiled successfully. Nodes: %s", list(graph.nodes))
    return compiled