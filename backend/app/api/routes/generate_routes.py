"""
Generation API Routes
=====================
POST /generate         – trigger a full pipeline run (async)
GET  /generate/{id}    – poll current pipeline status
GET  /generate/{id}/result   – retrieve final pipeline result
GET  /generate/topology      – pipeline topology metadata
"""

from __future__ import annotations

import re
import time
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.api.schemas.agent_schemas import (
    PipelineResultResponse,
    PipelineRunRequest,
    PipelineStatusResponse,
    PipelineTopologyResponse,
    NodeInfo,
    EdgeInfo,
)
from app.orchestrator.runner import PipelineRunner
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/generate", tags=["Generation"])

# In-memory store for active pipeline results (keyed by project_id).
# Sufficient for single-server deployments.
_pipeline_results: dict[str, dict[str, Any]] = {}
_runner = PipelineRunner()


def update_live_status(project_id: str, patch: dict) -> None:
    """Merge a partial status update into the in-memory store.

    Called by ws_routes or nodes to keep poll endpoint live.

    Args:
        project_id: Project identifier.
        patch:      Dict of fields to update.
    """
    if project_id in _pipeline_results:
        _pipeline_results[project_id] = {
            **_pipeline_results[project_id],
            **patch,
        }


# ─────────────────────────────────────────────────────────────────────────────
# POST /generate
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model   = PipelineStatusResponse,
    status_code      = status.HTTP_202_ACCEPTED,
    summary          = "Trigger the AI development pipeline",
    description      = (
        "Starts the 5-agent pipeline as a background task and returns "
        "immediately with status='pending'. Poll GET /generate/{id} for updates."
    ),
)
async def trigger_pipeline(
    request:          PipelineRunRequest,
    background_tasks: BackgroundTasks,
) -> PipelineStatusResponse:
    """Trigger the AI development pipeline.

    Args:
        request:          Pipeline run request body.
        background_tasks: FastAPI background task scheduler.

    Returns:
        PipelineStatusResponse with status='pending'.
    """
    # ── TEMPORARY DEBUG LOG ───────────────────────────────────────────
    logger.info("=== INCOMING REQUEST FIELDS ===")
    logger.info("project_name:        %s", request.project_name)
    logger.info("project_description: %s", request.project_description)
    logger.info("user_requirements:   %s", repr(request.user_requirements[:100] if request.user_requirements else None))
    logger.info("language:            %s", request.language)
    logger.info("================================")
    # ─────────────────────────────────────────────────────────────────
    
    project_id = request.project_id or _make_project_id(request.project_name)

    logger.info(
        "Pipeline trigger  project_id=%s  name=%s",
        project_id, request.project_name,
    )

    # Seed the in-memory store immediately so status polls work
    _pipeline_results[project_id] = {
        "project_id":       project_id,
        "pipeline_status":  "pending",
        "current_agent":    "",
        "completed_agents": [],
        "progress_pct":     0.0,
        "error":            None,
    }

    background_tasks.add_task(
        _run_pipeline_task,
        project_id          = project_id,
        project_name        = request.project_name,
        project_description = request.project_description,
        user_requirements   = request.user_requirements,
        language            = request.language,
        additional_notes    = request.additional_notes,
    )

    return PipelineStatusResponse(
        project_id       = project_id,
        pipeline_status  = "pending",
        current_agent    = "",
        completed_agents = [],
        progress_pct     = 0.0,
        message          = (
            f"Pipeline queued. "
            f"Poll GET /generate/{project_id} for updates."
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /generate/topology  (must be BEFORE /{project_id} to avoid shadowing)
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/topology",
    response_model = PipelineTopologyResponse,
    summary        = "Get pipeline topology",
)
async def get_topology() -> PipelineTopologyResponse:
    """Return the static pipeline graph topology.

    Returns:
        PipelineTopologyResponse with nodes and edges.
    """
    topo = _runner.get_pipeline_topology()
    return PipelineTopologyResponse(
        nodes         = [NodeInfo(**n) for n in topo["nodes"]],
        edges         = [EdgeInfo(**e) for e in topo["edges"]],
        entry_node    = topo["entry_node"],
        terminal_node = topo["terminal_node"],
        max_revisions = topo.get("max_revisions", 3),
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /generate/{project_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}",
    response_model = PipelineStatusResponse,
    summary        = "Poll pipeline status",
)
async def get_pipeline_status(project_id: str) -> PipelineStatusResponse:
    """Return the current status of a pipeline run.

    Args:
        project_id: Unique project identifier.

    Returns:
        PipelineStatusResponse.

    Raises:
        HTTPException 404: If no pipeline run found.
    """
    result = _pipeline_results.get(project_id)
    if result is None:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail      = f"No pipeline found for project_id='{project_id}'.",
        )

    return PipelineStatusResponse(
        project_id         = project_id,
        pipeline_status    = result.get("pipeline_status", "unknown"),
        current_agent      = result.get("current_agent", ""),
        completed_agents   = result.get("completed_agents", []),
        progress_pct       = result.get("progress_pct", 0.0),
        revision_iteration = result.get("revision_iteration", 0),
        message            = result.get("error") or _status_message(result),
        error              = result.get("error"),
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /generate/{project_id}/result
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}/result",
    response_model = PipelineResultResponse,
    summary        = "Retrieve full pipeline result",
)
async def get_pipeline_result(project_id: str) -> PipelineResultResponse:
    """Return the full result of a completed pipeline run.

    Args:
        project_id: Unique project identifier.

    Returns:
        PipelineResultResponse.

    Raises:
        HTTPException 404: Pipeline not found.
        HTTPException 409: Pipeline still running.
    """
    result = _pipeline_results.get(project_id)
    if result is None:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail      = f"No pipeline found for project_id='{project_id}'.",
        )

    ps = result.get("pipeline_status", "pending")
    if ps in {"pending", "running", "revision"}:
        raise HTTPException(
            status_code = status.HTTP_409_CONFLICT,
            detail      = (
                f"Pipeline '{project_id}' is still {ps}. "
                f"Poll GET /generate/{project_id} for updates."
            ),
        )
    
    from fastapi.responses import JSONResponse
    return JSONResponse(content=result)


# ─────────────────────────────────────────────────────────────────────────────
# Background task
# ─────────────────────────────────────────────────────────────────────────────

async def _run_pipeline_task(
    project_id:          str,
    project_name:        str,
    project_description: str,
    user_requirements:   str,
    language:            str,
    additional_notes:    str,
) -> None:
    """Execute the pipeline in the background and store the result.

    Args:
        project_id:          Unique project identifier.
        project_name:        Human-readable name.
        project_description: Short description.
        user_requirements:   Raw requirements text.
        language:            Target language.
        additional_notes:    Extra context.
    """
    _pipeline_results[project_id] = {
        **_pipeline_results.get(project_id, {}),
        "pipeline_status": "running",
        "current_agent":   "requirements",
        "completed_agents": [],
        "progress_pct":     0.0,
    }

    # Register a live-update callback so node WS broadcasts also update
    # the poll endpoint — nodes import this and call it after each broadcast
    from app.orchestrator import nodes as _nodes
    _nodes._live_update_fn = update_live_status

    try:
        result = await _runner.run_pipeline(
            project_id          = project_id,
            project_name        = project_name,
            project_description = project_description,
            user_requirements   = user_requirements,
            language            = language,
            additional_notes    = additional_notes,
        )
        _pipeline_results[project_id] = result
        logger.info(
            "Background pipeline complete  project=%s  success=%s",
            project_id, result.get("success"),
        )
    except Exception as exc:
        logger.exception("Background pipeline error: %s", exc)
        _pipeline_results[project_id] = {
            "project_id":       project_id,
            "pipeline_status":  "failed",
            "success":          False,
            "error":            str(exc),
            "completed_agents": [],
            "progress_pct":     0.0,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────────────────────

def _make_project_id(project_name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", project_name).strip("-").lower()
    return f"{slug}-{int(time.time())}"


def _status_message(result: dict[str, Any]) -> str:
    ps        = result.get("pipeline_status", "unknown")
    completed = result.get("completed_agents", [])
    agent     = result.get("current_agent", "unknown")
    if ps == "running":
        return f"Running — agent: {agent} ({len(completed)}/5 complete)"
    if ps == "revision":
        return (
            f"Revision {result.get('revision_iteration', 0)} — "
            f"fixing bugs detected by tester"
        )
    if ps == "completed":
        return f"Completed — {len(completed)} agents finished."
    if ps == "failed":
        return f"Failed: {result.get('error', 'unknown error')}"
    return f"Status: {ps}"