/**
 * useRealtimeGeneration — thin hook over GenerationContext.
 *
 * Provides the exact API that ProjectInputPage expects.
 */

import { useCallback } from 'react';
import { useGeneration } from '../context/GenerationContext';

export const GenPhase = {
  IDLE:      'idle',
  PENDING:   'pending',
  RUNNING:   'running',
  REVISION:  'revision',
  COMPLETED: 'completed',
  FAILED:    'failed',
};

export function useRealtimeGeneration() {
  const ctx = useGeneration();

  const isLoading  = ['pending', 'running', 'revision'].includes(ctx.status);
  const isComplete = ctx.status === 'completed';
  const isFailed   = ctx.status === 'failed';

  return {
    // State
    phase:    ctx.status,
    wsState:  ctx.wsState,
    result:   ctx.result,
    error:    ctx.error,
    elapsed:  ctx.elapsedSeconds,
    events:   ctx.events,

    // Progress
    currentAgent:       ctx.currentAgent,
    completedAgents:    ctx.completedAgents,
    progressPct:        ctx.progressPct,
    revisionIteration:  ctx.revisionIteration,
    projectId:          ctx.projectId,
    projectName:        ctx.projectName,

    // Flags
    isLoading,
    isComplete,
    isFailed,

    // Actions
    startGeneration: ctx.startGeneration,
    reset:           ctx.reset,
  };
}