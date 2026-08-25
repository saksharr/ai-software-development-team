/**
 * GenerationContext — global state for the active pipeline run.
 *
 * Stores:
 *  • projectId        – UUID returned by POST /generate
 *  • status           – current pipeline_status string
 *  • completedAgents  – list of finished agent names
 *  • progressPct      – 0-100 float
 *  • result           – full result object once complete
 *  • error            – error string if failed
 *  • events           – all WebSocket events received
 *  • currentAgent     – name of the currently running agent
 *  • revisionIteration– current revision loop count
 */

import {
  createContext,
  useCallback,
  useContext,
  useReducer,
  useRef,
} from 'react';
import { generateProject, getGenerationResult, pollGenerationStatus } from '../api/axiosClient';
import { pipelineWs } from '../api/websocket';

// ── State shape ──────────────────────────────────────────────────────

const INITIAL = {
  projectId:          null,
  projectName:        '',
  status:             'idle',        // idle | pending | running | revision | completed | failed
  currentAgent:       '',
  completedAgents:    [],
  progressPct:        0,
  revisionIteration:  0,
  result:             null,
  error:              null,
  events:             [],
  wsState:            'closed',
  elapsedSeconds:     0,
};

// ── Reducer ──────────────────────────────────────────────────────────

function reducer(state, action) {
  switch (action.type) {

    case 'START':
      return {
        ...INITIAL,
        status:      'pending',
        projectId:   action.projectId,
        projectName: action.projectName,
      };

    case 'WS_STATE':
      return { ...state, wsState: action.wsState };

    case 'EVENT': {
      const ev     = action.event;
      const events = [...state.events, ev];
      const base   = { ...state, events };

      switch (ev.event_type) {

        case 'agent_start':
          return {
            ...base,
            status:       'running',
            currentAgent: ev.agent || ev.data?.agent || '',
          };

        case 'agent_end': {
          const agent     = ev.agent || ev.data?.agent || '';
          const completed = state.completedAgents.includes(agent)
            ? state.completedAgents
            : [...state.completedAgents, agent];
          const pct = Math.round((completed.length / 5) * 100);
          return {
            ...base,
            completedAgents: completed,
            progressPct:     pct,
            currentAgent:    agent,
          };
        }

        case 'progress':
          return {
            ...base,
            status:            ev.pipeline_status || base.status,
            // Only update completedAgents if poll returned MORE agents than we already have.
            // Empty array from DB poll must NOT overwrite WS-accumulated agents.
            completedAgents:   (ev.completed_agents?.length > 0)
                                 ? ev.completed_agents
                                 : base.completedAgents,
            // Only update progress if poll returned a higher value.
            // 0 from DB poll must NOT overwrite a positive WS value.
            progressPct:       (ev.progress_pct > 0)
                                 ? ev.progress_pct
                                 : base.progressPct,
            currentAgent:      ev.current_agent    || base.currentAgent,
            revisionIteration: ev.revision_iteration ?? base.revisionIteration,
          };

        case 'revision_triggered':
          return {
            ...base,
            status:            'revision',
            revisionIteration: ev.data?.iteration ?? state.revisionIteration,
          };

        case 'pipeline_end':
        case 'pipeline_complete':
          return {
            ...base,
            status:      ev.success ? 'completed' : 'failed',
            progressPct: ev.success ? 100 : base.progressPct,
            error:       ev.success ? null : (ev.message || 'Pipeline failed'),
          };

        case 'agent_error':
          return {
            ...base,
            status: 'failed',
            error:  ev.data?.error || ev.message || 'Agent error',
          };

        default:
          return base;
      }
    }

    case 'RESULT':
      return {
        ...state,
        status:      'completed',
        result:      action.result,
        progressPct: 100,
        error:       null,
      };

    case 'ERROR':
      return {
        ...state,
        status: 'failed',
        error:  action.error,
      };

    case 'ELAPSED':
      return { ...state, elapsedSeconds: action.seconds };

    case 'RESET':
      return INITIAL;

    default:
      return state;
  }
}

// ── Context ──────────────────────────────────────────────────────────

const GenerationContext = createContext(null);

export function GenerationProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, INITIAL);
  const timerRef          = useRef(null);
  const startTimeRef      = useRef(null);
  const pollRef           = useRef(null);

  // ── Elapsed timer ────────────────────────────────────────────────

  const startTimer = useCallback(() => {
    startTimeRef.current = Date.now();
    timerRef.current = setInterval(() => {
      const secs = Math.floor((Date.now() - startTimeRef.current) / 1000);
      dispatch({ type: 'ELAPSED', seconds: secs });
    }, 1000);
  }, []);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // ── Polling fallback ─────────────────────────────────────────────

  const startPolling = useCallback((projectId) => {
    // Poll every 3 seconds as a fallback to WebSocket
    pollRef.current = setInterval(async () => {
      try {
        const { data } = await pollGenerationStatus(projectId);
        if (!data) return;

        dispatch({
          type:  'EVENT',
          event: {
            event_type:         'progress',
            pipeline_status:    data.pipeline_status,
            completed_agents:   data.completed_agents || [],
            progress_pct:       data.progress_pct     || 0,
            current_agent:      data.current_agent    || '',
            revision_iteration: data.revision_iteration || 0,
          },
        });

        // Stop polling when done
        if (['completed', 'failed'].includes(data.pipeline_status)) {
          clearInterval(pollRef.current);
          pollRef.current = null;
          stopTimer();

          if (data.pipeline_status === 'completed') {
            // Fetch the full result
            try {
              const res = await getGenerationResult(projectId);
              dispatch({ type: 'RESULT', result: res.data });
            } catch (e) {
              console.error('Failed to fetch result:', e);
            }
          } else {
            dispatch({
              type:  'ERROR',
              error: data.error || data.message || 'Pipeline failed',
            });
          }
        }
      } catch (err) {
        console.error('Poll error:', err);
      }
    }, 3000);
  }, [stopTimer]);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  // ── Start generation ─────────────────────────────────────────────

  const startGeneration = useCallback(async (formData) => {
    try {
      // POST to backend
      const response = await generateProject(formData);
      const { project_id, pipeline_status, message } = response.data;

      if (!project_id) {
        throw new Error('Backend did not return a project_id');
      }

      dispatch({
        type:        'START',
        projectId:   project_id,
        projectName: formData.project_name || formData.name || 'Project',
      });

      startTimer();

      // Connect WebSocket for real-time events
      pipelineWs.connect(
        project_id,
        (event) => {
          dispatch({ type: 'EVENT', event });

          // When pipeline completes, fetch full result
          if (
            event.event_type === 'pipeline_end' ||
            event.event_type === 'pipeline_complete'
          ) {
            stopTimer();
            stopPolling();
            if (event.success) {
              getGenerationResult(project_id)
                .then((res) => dispatch({ type: 'RESULT', result: res.data }))
                .catch((e) => console.error('Result fetch failed:', e));
            }
          }
        },
        (wsState) => dispatch({ type: 'WS_STATE', wsState }),
      );

      // Also start polling as fallback
      startPolling(project_id);

    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        err.message ||
        'Failed to start generation';
      dispatch({ type: 'ERROR', error: msg });
      console.error('startGeneration error:', err);
    }
  }, [startTimer, stopTimer, startPolling, stopPolling]);

  // ── Reset ────────────────────────────────────────────────────────

  const reset = useCallback(() => {
    pipelineWs.disconnect();
    stopTimer();
    stopPolling();
    dispatch({ type: 'RESET' });
  }, [stopTimer, stopPolling]);

  return (
    <GenerationContext.Provider
      value={{ ...state, startGeneration, reset }}
    >
      {children}
    </GenerationContext.Provider>
  );
}

export function useGeneration() {
  const ctx = useContext(GenerationContext);
  if (!ctx) throw new Error('useGeneration must be used inside GenerationProvider');
  return ctx;
}