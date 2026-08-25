"""
WebSocket Connection Manager.

Maintains the registry of all active WebSocket connections grouped
by project_id.  Provides thread-safe broadcast helpers used by
the pipeline callback layer (callbacks.py).

Design decisions:
  • Connections are stored in a dict[project_id → set[WebSocket]].
  • Broadcast is async-first; a sync shim is provided for use inside
    synchronous LangGraph node functions running in a thread pool.
  • JSON serialisation happens once per broadcast, not once per socket,
    so O(connections_per_project) serialisations are avoided.
  • Disconnection errors during broadcast are caught individually so
    one slow/dead client cannot block delivery to healthy clients.
"""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from app.utils.logger import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """Registry and broadcaster for active WebSocket connections.

    Attributes:
        _connections: Mapping from project_id to a set of active sockets.
        _lock: Asyncio lock protecting _connections mutations.
    """

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    # ── Lifecycle ─────────────────────────────────────────────────────

    async def connect(self, websocket: WebSocket, project_id: str) -> None:
        """Accept and register a new WebSocket connection.

        Args:
            websocket: The FastAPI WebSocket instance.
            project_id: Identifies which pipeline this client is watching.
        """
        await websocket.accept()
        async with self._lock:
            self._connections[project_id].add(websocket)

        logger.info(
            "WS connected  project=%s  total_for_project=%d",
            project_id,
            len(self._connections[project_id]),
        )

    async def disconnect(self, websocket: WebSocket, project_id: str) -> None:
        """Remove a WebSocket from the registry.

        Args:
            websocket: The socket to remove.
            project_id: The project it was subscribed to.
        """
        async with self._lock:
            self._connections[project_id].discard(websocket)
            if not self._connections[project_id]:
                del self._connections[project_id]

        logger.info("WS disconnected  project=%s", project_id)

    # ── Broadcast helpers ─────────────────────────────────────────────

    async def broadcast(
        self,
        project_id: str,
        payload: dict[str, Any] | BaseModel,
    ) -> int:
        """Broadcast a JSON message to all clients watching a project.

        Args:
            project_id: Target project / pipeline identifier.
            payload: Either a plain dict or a Pydantic model.
                     Serialised once before iterating over sockets.

        Returns:
            Number of clients that received the message.
        """
        if isinstance(payload, BaseModel):
            text = payload.model_dump_json()
        else:
            text = json.dumps(payload, default=str)

        dead: list[WebSocket] = []
        sent = 0

        sockets = set(self._connections.get(project_id, set()))
        for ws in sockets:
            try:
                await ws.send_text(text)
                sent += 1
            except Exception as exc:
                logger.debug("WS send failed (marking dead): %s", exc)
                dead.append(ws)

        # Prune dead connections
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections[project_id].discard(ws)

        return sent

    def broadcast_sync(
        self,
        project_id: str,
        payload: dict[str, Any] | BaseModel,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        """Fire-and-forget broadcast callable from synchronous code.

        LangGraph node functions run in a ThreadPoolExecutor; they cannot
        directly await coroutines.  This method schedules the async
        broadcast onto the running event loop.

        Args:
            project_id: Target project identifier.
            payload: Message to broadcast.
            loop: The running asyncio event loop.  If None, attempts to
                  get the running loop automatically.
        """
        try:
            ev_loop = loop or asyncio.get_running_loop()
            ev_loop.call_soon_threadsafe(
                lambda: ev_loop.create_task(
                    self.broadcast(project_id, payload)
                )
            )
        except RuntimeError:
            pass  # No event loop running (tests / CLI)

    async def broadcast_log(
        self,
        project_id: str,
        text: str,
        level: str = "info",
        agent: str = "orchestrator",
    ) -> None:
        """Convenience method to broadcast a single log line.

        Args:
            project_id: Target project identifier.
            text: Log message text.
            level: Severity level string.
            agent: Name of the emitting agent.
        """
        await self.broadcast(
            project_id,
            {
                "event_type": "log_line",
                "project_id": project_id,
                "timestamp":  datetime.now(timezone.utc).isoformat(),
                "level":      level,
                "agent":      agent,
                "text":       text,
                "message":    text,
            },
        )

    # ── Introspection ─────────────────────────────────────────────────

    def connection_count(self, project_id: str) -> int:
        """Return the number of active connections for a project.

        Args:
            project_id: Target project identifier.

        Returns:
            Integer count of active WebSocket connections.
        """
        return len(self._connections.get(project_id, set()))

    def all_project_ids(self) -> list[str]:
        """Return every project_id that has at least one live connection.

        Returns:
            List of project_id strings.
        """
        return list(self._connections.keys())


# Module-level singleton used by both ws_routes and callbacks
manager = ConnectionManager()