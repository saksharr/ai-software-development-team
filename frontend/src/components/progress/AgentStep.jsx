import AgentStepIcon from './AgentStepIcon';
import AgentStepDetails from './AgentStepDetails';
import { AGENT_STEPS, StepStatus } from '../../utils/constants';

/**
 * A single row in the progress timeline representing one agent.
 *
 * @param {{
 *   agentKey: string,
 *   status: string,
 *   elapsed?: number,
 *   summary?: string,
 *   isLast?: boolean,
 *   revisionIteration?: number,
 * }} props
 */
export default function AgentStep({
  agentKey,
  status,
  elapsed,
  summary,
  isLast = false,
  revisionIteration = 0,
}) {
  const step = AGENT_STEPS[agentKey];
  if (!step) return null;

  /** Status-dependent label text. */
  const statusLabel = {
    [StepStatus.COMPLETED]: 'Completed',
    [StepStatus.RUNNING]:   'Running…',
    [StepStatus.FAILED]:    'Failed',
    [StepStatus.REVISION]:  `Revision #${revisionIteration}`,
    [StepStatus.PENDING]:   'Pending',
  }[status] || 'Pending';

  /** Row bg / border depending on status. */
  const rowClasses = {
    [StepStatus.COMPLETED]: 'bg-green-50/50',
    [StepStatus.RUNNING]:   `${step.bgColor} border ${step.borderColor}`,
    [StepStatus.FAILED]:    'bg-red-50/50 border border-red-200',
    [StepStatus.REVISION]:  'bg-amber-50/50 border border-amber-200',
    [StepStatus.PENDING]:   'bg-white',
  }[status] || 'bg-white';

  return (
    <div className="flex gap-4">
      {/* ── Vertical line + icon column ────────────────────────── */}
      <div className="flex flex-col items-center">
        <AgentStepIcon status={status} revisionIteration={revisionIteration} />
        {!isLast && (
          <div
            className={`w-0.5 flex-1 mt-1 transition-colors duration-500 ${
              status === StepStatus.COMPLETED
                ? 'bg-green-300'
                : status === StepStatus.RUNNING
                  ? 'bg-brand-300 animate-pulse'
                  : 'bg-gray-200'
            }`}
          />
        )}
      </div>

      {/* ── Content column ─────────────────────────────────────── */}
      <div className={`flex-1 pb-6 ${isLast ? '' : ''}`}>
        <div className={`rounded-xl p-4 transition-all duration-300 ${rowClasses}`}>
          {/* Agent name + status */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="text-xl">{step.icon}</span>
              <div>
                <h4
                  className={`text-sm font-semibold ${
                    status === StepStatus.PENDING ? 'text-gray-400' : 'text-gray-900'
                  }`}
                >
                  {step.label}
                </h4>
                <p className="text-xs text-gray-500 mt-0.5">
                  {step.description}
                </p>
              </div>
            </div>
            <span
              className={`text-xs font-medium px-2.5 py-1 rounded-full ${
                status === StepStatus.COMPLETED
                  ? 'bg-green-100 text-green-700'
                  : status === StepStatus.RUNNING
                    ? 'bg-brand-100 text-brand-700 animate-pulse'
                    : status === StepStatus.FAILED
                      ? 'bg-red-100 text-red-700'
                      : status === StepStatus.REVISION
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-gray-100 text-gray-400'
              }`}
            >
              {statusLabel}
            </span>
          </div>

          {/* Timing and summary */}
          <AgentStepDetails status={status} elapsed={elapsed} summary={summary} />
        </div>
      </div>
    </div>
  );
}