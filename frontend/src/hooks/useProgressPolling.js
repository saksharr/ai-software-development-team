import { useEffect, useRef, useCallback, useState } from 'react';
import { pollPipelineStatus } from '../api/axiosClient';
import { POLL_INTERVAL_MS } from '../utils/constants';

/**
 * HTTP polling fallback for environments without WebSocket support.
 *
 * Polls GET /agents/status/{projectId} at regular intervals until the
 * pipeline reaches a terminal status (completed | failed).
 *
 * @param {string | null} projectId – null = polling disabled.
 * @returns {{ statusData: object | null, isPolling: boolean, error: string | null }}
 */
export function useProgressPolling(projectId) {
  const [statusData, setStatusData] = useState(null);
  const [isPolling, setIsPolling] = useState(false);
  const [error, setError] = useState(null);
  const intervalRef = useRef(null);

  const stopPolling = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setIsPolling(false);
  }, []);

  useEffect(() => {
    if (!projectId) {
      stopPolling();
      return;
    }

    setIsPolling(true);
    setError(null);

    const poll = async () => {
      try {
        const res = await pollPipelineStatus(projectId);
        const data = res.data;
        setStatusData(data);

        // Stop when terminal
        if (['completed', 'failed'].includes(data.pipeline_status)) {
          stopPolling();
        }
      } catch (err) {
        console.error('[Poll] Error:', err);
        setError(err.message);
      }
    };

    // Immediate first poll
    poll();
    intervalRef.current = setInterval(poll, POLL_INTERVAL_MS);

    return () => stopPolling();
  }, [projectId, stopPolling]);

  return { statusData, isPolling, error };
}