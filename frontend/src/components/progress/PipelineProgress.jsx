/**
 * PipelineProgress — main pipeline progress orchestrator component.
 *
 * Bridges the flat state from useGeneration() context into the shape
 * that PipelineHeader, PipelineTimeline, and LiveLogFeed expect.
 *
 * Key fixes:
 *  1. Was importing useGenerationContext() which doesn't exist — now uses useGeneration().
 *  2. Was expecting a nested `progress` object — context exposes flat state.
 *  3. Derives agentStatuses / agentTimings / agentSummaries from completedAgents + currentAgent.
 */

import { useGeneration } from '../../context/GenerationContext';
import PipelineHeader   from './PipelineHeader';
import PipelineTimeline from './PipelineTimeline';
import LiveLogFeed      from './LiveLogFeed';
import { ALL_AGENTS }   from '../../utils/constants';

/**
 * Build an agentStatuses dict from flat context state.
 *
 * @param {string[]} completedAgents  - agents that have finished
 * @param {string}   currentAgent     - agent currently running
 * @param {boolean}  isFailed         - whether pipeline has failed
 * @returns {Object<string, 'pending'|'running'|'completed'|'failed'>}
 */
function buildAgentStatuses(completedAgents, currentAgent, isFailed) {
  return Object.fromEntries(
    ALL_AGENTS.map((key) => {
      if (completedAgents.includes(key)) return [key, 'completed'];
      if (currentAgent === key)          return [key, isFailed ? 'failed' : 'running'];
      return [key, 'pending'];
    })
  );
}

/**
 * @param {{
 *   projectId: string | null,
 *   elapsed?: number,
 * }} props
 */
export default function PipelineProgress({ elapsed = 0 }) {
  const {
    status,
    currentAgent,
    completedAgents,
    progressPct,
    revisionIteration,
    events,
  } = useGeneration();

  const isFailed = status === 'failed';

  // Derive the shape that child components expect
  const agentStatuses = buildAgentStatuses(completedAgents, currentAgent, isFailed);

  // Timings: read from agent_end events
  const agentTimings = {};
  const agentSummaries = {};
  for (const ev of events) {
    if (ev.event_type === 'agent_end' && ev.agent) {
      if (ev.elapsed_seconds != null) agentTimings[ev.agent]  = ev.elapsed_seconds;
      if (ev.message)                 agentSummaries[ev.agent] = ev.message;
    }
  }

  // Count bugs from events
  let severeBugCount = 0;
  let totalBugsFound = 0;
  const bugEvent = [...events].reverse().find((ev) => ev.event_type === 'bugs_classified');
  if (bugEvent?.data) {
    severeBugCount = bugEvent.data.severe ?? 0;
    totalBugsFound = bugEvent.data.total  ?? 0;
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PipelineHeader
        pipelineStatus    ={status}
        progressPct       ={progressPct}
        elapsed           ={elapsed}
        revisionIteration ={revisionIteration}
        maxRevisions      ={3}
        severeBugCount    ={severeBugCount}
        totalBugsFound    ={totalBugsFound}
      />

      <PipelineTimeline
        agentStatuses     ={agentStatuses}
        agentTimings      ={agentTimings}
        agentSummaries    ={agentSummaries}
        revisionIteration ={revisionIteration}
      />

      <LiveLogFeed events={events} />
    </div>
  );
}