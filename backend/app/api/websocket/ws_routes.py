"""
WebSocket route definition.

Single endpoint:  ws://<host>/ws/pipeline/{project_id}

Lifecycle:
  1. Client connects → server sends ws_connected confirmation.
  2. Server subscribes client to project_id channel.
  3. Client may send { "event_type": "ping" } → server replies with pong.
  4. Client may send { "event_type": "subscribe", "project_id": "…" }
     to resubscribe without reconnecting.
  5. On disconnect (intentional or network error) the socket is removed
     from the registry.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.api.websocket.connection_manager import manager
from app.api.websocket.ws_schemas import WsError, WsPong
from app.utils.logger import get_logger

logger = get_logger(__name__)

ws_router = APIRouter(tags=["WebSocket"])


@ws_router.websocket("/ws/pipeline/{project_id}")
async def pipeline_websocket(
    websocket: WebSocket,
    project_id: str,
) -> None:
    """WebSocket endpoint for real-time pipeline event streaming.

    The server pushes structured JSON messages defined in ws_schemas.py
    as pipeline events occur.  The client may send ping messages to keep
    the connection alive.

    Args:
        websocket: The WebSocket connection instance.
        project_id: The generation / project UUID to subscribe to.
            Must match the ID returned by POST /generate.
    """
    await manager.connect(websocket, project_id)

    # Send immediate connection confirmation
    await websocket.send_json({
        "event_type": "ws_connected",
        "project_id": project_id,
        "timestamp":  datetime.now(timezone.utc).isoformat(),
        "message":    f"Connected to pipeline stream for project '{project_id}'.",
    })

    logger.info("WS session started  project=%s", project_id)

    try:
        while True:
            # Wait for client messages (ping / subscribe)
            raw = await websocket.receive_text()

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json(
                    WsError(
                        project_id=project_id,
                        code="PARSE_ERROR",
                        detail="Message is not valid JSON.",
                    ).model_dump()
                )
                continue

            event_type = msg.get("event_type", "")

            if event_type == "ping":
                await websocket.send_json(
                    WsPong(
                        project_id=project_id,
                        message="pong",
                    ).model_dump()
                )

            elif event_type == "subscribe":
                # Allow client to resubscribe to a different project_id
                new_pid = msg.get("project_id", project_id)
                if new_pid != project_id:
                    await manager.disconnect(websocket, project_id)
                    await manager.connect(websocket, new_pid)
                    await websocket.send_json({
                        "event_type": "subscribed",
                        "project_id": new_pid,
                        "timestamp":  datetime.now(timezone.utc).isoformat(),
                        "message":    f"Subscribed to project '{new_pid}'.",
                    })

            else:
                logger.debug(
                    "Unknown WS client message type: '%s'", event_type
                )

    except WebSocketDisconnect as exc:
        logger.info(
            "WS client disconnected  project=%s  code=%s",
            project_id,
            exc.code,
        )
    except Exception as exc:
        logger.exception("WS error  project=%s: %s", project_id, exc)
    finally:
        await manager.disconnect(websocket, project_id)
