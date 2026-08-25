import { useEffect, useRef, useState, useCallback } from 'react';
import { pipelineWs, WsReadyState } from '../api/websocket';

/**
 * React hook wrapping the singleton PipelineWebSocket.
 *
 * @param {string | null} projectId  – null disables connection.
 * @param {(event: object) => void}  onEvent
 * @returns {{ wsState: string, disconnect: () => void }}
 */
export function useWebSocket(projectId, onEvent) {
  const [wsState, setWsState] = useState(WsReadyState.CLOSED);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!projectId) {
      pipelineWs.disconnect();
      setWsState(WsReadyState.CLOSED);
      return;
    }

    pipelineWs.connect(
      projectId,
      (ev) => onEventRef.current(ev),
      (state) => setWsState(state),
    );

    return () => pipelineWs.disconnect();
  }, [projectId]);

  const disconnect = useCallback(() => pipelineWs.disconnect(), []);
  return { wsState, disconnect };
}