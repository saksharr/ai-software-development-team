import AgentStep from './AgentStep';
import { ALL_AGENTS } from '../../utils/constants';

/**
 * Vertical timeline of all 5 agent steps.
 *
 * @param {{
 *   agentStatuses: Object<string, string>,
 *   agentTimings: Object<string, number>,
 *   agentSummaries: Object<string, string>,
 *   revisionIteration: number,
 * }} props
 */
export default function PipelineTimeline({
  agentStatuses,
  agentTimings,
  agentSummaries,
  revisionIteration,
}) {
  return (
    <div className="card p-6">
      {ALL_AGENTS.map((key, idx) => (
        <AgentStep
          key={`${key}-${revisionIteration}`}
          agentKey={key}
          status={agentStatuses[key] || 'pending'}
          elapsed={agentTimings[key]}
          summary={agentSummaries[key]}
          isLast={idx === AGENT_KEYS.length - 1}
          revisionIteration={key === 'developer' ? revisionIteration : 0}
        />
      ))}
    </div>
  );
}