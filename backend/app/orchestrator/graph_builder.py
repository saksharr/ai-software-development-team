"""
LangGraph Graph Construction — with revision loop.

Pipeline topology:

    START → requirements → architect → developer → tester ──┐
                                          ↑                  │ severe bugs
                                          └──────────────────┘
                                                   │ no severe bugs / cap reached
                                                   ↓
                                                 docs → END
"""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.orchestrator.edges import (
    route_after_architect,
    route_after_developer,
    route_after_docs,
    route_after_requirements,
    route_after_tester,
)
from app.orchestrator.nodes import (
    architect_node,
    developer_node,
    docs_node,
    requirements_node,
    tester_node,
)
from app.orchestrator.state import AgentState, MAX_REVISION_ITERATIONS
from app.utils.logger import get_logger

logger = get_logger(__name__)

NODE_REGISTRY: list[tuple[str, Any]] = [
    ("requirements", requirements_node),
    ("architect",    architect_node),
    ("developer",    developer_node),
    ("tester",       tester_node),
    ("docs",         docs_node),
]

EDGE_REGISTRY: list[tuple[str, Any, dict[str, str]]] = [
    (
        "requirements",
        route_after_requirements,
        {"architect": "architect", END: END},
    ),
    (
        "architect",
        route_after_architect,
        {"developer": "developer", END: END},
    ),
    (
        "developer",
        route_after_developer,
        {"tester": "tester", END: END},
    ),
    (
        "tester",
        route_after_tester,
        {"developer": "developer", "docs": "docs", END: END},
    ),
    (
        "docs",
        route_after_docs,
        {END: END},
    ),
]


def build_graph(checkpointer: Any = None) -> Any:
    """Construct and compile the LangGraph StateGraph.

    Args:
        checkpointer: Optional LangGraph checkpointer for state persistence.

    Returns:
        Compiled StateGraph ready for invocation.
    """
    safe_limit = (MAX_REVISION_ITERATIONS + 1) * 2 + len(NODE_REGISTRY) + 4

    logger.info(
        "Building pipeline: nodes=%d  max_revisions=%d  "
        "recommended_recursion_limit=%d",
        len(NODE_REGISTRY),
        MAX_REVISION_ITERATIONS,
        safe_limit,
    )

    graph = StateGraph(AgentState)

    for node_name, node_fn in NODE_REGISTRY:
        graph.add_node(node_name, node_fn)
        logger.debug("Registered node: %s", node_name)

    graph.add_edge(START, "requirements")

    for source, routing_fn, target_map in EDGE_REGISTRY:
        graph.add_conditional_edges(source, routing_fn, target_map)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = graph.compile(**compile_kwargs)
    logger.info("Pipeline compiled ✓  recursion_limit=%d", safe_limit)
    return compiled


def get_graph_metadata() -> dict[str, Any]:
    """Return serialisable pipeline topology description."""
    safe_limit = (MAX_REVISION_ITERATIONS + 1) * 2 + len(NODE_REGISTRY) + 4
    return {
        "nodes": [
            {"name": name, "function": fn.__name__}
            for name, fn in NODE_REGISTRY
        ],
        "edges": [
            {
                "source":     source,
                "routing_fn": fn.__name__,
                "targets":    list(target_map.keys()),
            }
            for source, fn, target_map in EDGE_REGISTRY
        ],
        "entry_node":           "requirements",
        "terminal_node":        "docs",
        "revision_loop":        {"from": "tester", "to": "developer"},
        "max_revisions":        MAX_REVISION_ITERATIONS,
        "safe_recursion_limit": safe_limit,
    }


# ── Lazy graph singleton ──────────────────────────────────────────────────────
# Built on first import, NOT at module load time of other modules.
# This prevents crashes during settings validation at startup.

_pipeline_graph = None


def get_pipeline_graph() -> Any:
    """Return the compiled pipeline graph (built on first call).

    Returns:
        Compiled StateGraph.
    """
    global _pipeline_graph
    if _pipeline_graph is None:
        _pipeline_graph = build_graph()
    return _pipeline_graph