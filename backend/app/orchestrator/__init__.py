"""
Orchestrator package.

Exposes the compiled pipeline graph via get_pipeline_graph()
to avoid module-level construction at import time.
"""

from app.orchestrator.graph_builder import get_pipeline_graph, get_graph_metadata
from app.orchestrator.state import (
    AgentState,
    make_initial_state,
    get_pipeline_progress,
    classify_bugs,
    should_revise,
    revision_limit_reached,
    build_revision_context,
    build_revision_record,
    MAX_REVISION_ITERATIONS,
    SEVERE_BUG_SEVERITIES,
)

__all__ = [
    "get_pipeline_graph",
    "get_graph_metadata",
    "AgentState",
    "make_initial_state",
    "get_pipeline_progress",
    "classify_bugs",
    "should_revise",
    "revision_limit_reached",
    "build_revision_context",
    "build_revision_record",
    "MAX_REVISION_ITERATIONS",
    "SEVERE_BUG_SEVERITIES",
]