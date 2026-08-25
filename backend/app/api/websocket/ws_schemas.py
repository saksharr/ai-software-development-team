"""
WebSocket message schemas.

All messages sent over the WebSocket use these Pydantic models
to ensure consistent structure.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class WsBaseMessage(BaseModel):
    """Base class for all WebSocket messages."""
    event_type: str
    project_id: str
    timestamp:  str = Field(default_factory=_now_iso)
    message:    str = ""


class WsPong(WsBaseMessage):
    """Response to a client ping."""
    event_type: str = "pong"


class WsError(WsBaseMessage):
    """Error message sent to client."""
    event_type: str = "error"
    code:       str = "UNKNOWN_ERROR"
    detail:     str = ""


class WsAgentStart(WsBaseMessage):
    """Broadcast when an agent begins execution."""
    event_type: str = "agent_start"
    agent:      str = ""


class WsAgentEnd(WsBaseMessage):
    """Broadcast when an agent completes successfully."""
    event_type:       str   = "agent_end"
    agent:            str   = ""
    elapsed_seconds:  float = 0.0
    summary:          str   = ""


class WsAgentError(WsBaseMessage):
    """Broadcast when an agent fails."""
    event_type: str = "agent_error"
    agent:      str = ""
    error:      str = ""


class WsProgress(WsBaseMessage):
    """Broadcast pipeline progress updates."""
    event_type:         str        = "progress"
    completed_agents:   list[str]  = Field(default_factory=list)
    progress_pct:       float      = 0.0
    current_agent:      str        = ""
    revision_iteration: int        = 0


class WsPipelineComplete(WsBaseMessage):
    """Broadcast when the full pipeline finishes."""
    event_type:             str  = "pipeline_complete"
    success:                bool = False
    generated_file_count:   int  = 0
    test_file_count:        int  = 0
    doc_file_count:         int  = 0
    total_elapsed_seconds:  float = 0.0
    revision_iterations:    int  = 0