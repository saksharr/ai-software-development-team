import { AGENT_STEPS, StepStatus } from '../../utils/constants';
import { formatDuration } from '../../utils/formatters';

const STATUS_CONFIG = {
  [StepStatus.PENDING]:   { icon: '⬜', bar: 'bg-gray-200',   label: 'Pending',    labelClass: 'text-gray-400 bg-gray-50' },
  [StepStatus.RUNNING]:   { icon: '⏳', bar: 'bg-brand-500',  label: 'Running…',   labelClass: 'text-brand-700 bg-brand-50 animate-pulse' },
  [StepStatus.COMPLETED]: { icon: '✅', bar: 'bg-green-500',  label: 'Completed',  labelClass: 'text-green-700 bg-green-50' },
  [StepStatus.FAILED]:    { icon: '❌', bar: 'bg-red-500',    label: 'Failed',     labelClass: 'text-red-700   bg-red-50' },
  [StepStatus.REVISION]:  { icon: '🔄', bar: 'bg-amber-500',  label: 'Revision',   labelClass: 'text-amber-700 bg-amber-50 animate-pulse' },
};

/**
 * Single row in the real-time agent timeline.
 *
 * @param {{
 *   agentKey: string,
 *   status: string,
 *   elapsed?: number,
 *   summary?: string,
 *   outputPreview?: string,
 *   revisionIteration?: number,
 *   isLast?: boolean,
 * }} props
 */
export default function AgentStatusRow({
  agentKey,
  status,
  elapsed,
  summary,
  outputPreview,
  revisionIteration = 0,
  isLast = false,
}) {
  const step   = AGENT_STEPS[agentKey];
  const cfg    = STATUS_CONFIG[status] || STATUS_CONFIG[StepStatus.PENDING];
  if (!step) return null;

  const isRunning   = status === StepStatus.RUNNING;
  const isCompleted = status === StepStatus.COMPLETED;
  const isRevision  = status === StepStatus.REVISION;

  return (
    <div className="flex gap-3">
      {/* Timeline spine */}
      <div className="flex flex-col items-center gap-0">
        <div className={`
          flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full
          text-lg ring-2 ring-white transition-all duration-300
          ${isRunning   ? 'ring-brand-300 bg-brand-50 shadow-lg shadow-brand-100' : ''}
          ${isCompleted ? 'ring-green-300 bg-green-50' : ''}
          ${isRevision  ? 'ring-amber-300 bg-amber-50' : ''}
          ${status === StepStatus.PENDING ? 'ring-gray-200 bg-gray-50' : ''}
          ${status === StepStatus.FAILED  ? 'ring-red-300  bg-red-50'  : ''}
        `}>
          {cfg.icon}
        </div>
        {!isLast && (
          <div className={`w-0.5 flex-1 min-h-[24px] transition-colors duration-500 ${
            isCompleted ? 'bg-green-300' :
            isRunning   ? 'bg-brand-300 animate-pulse' : 'bg-gray-200'
          }`} />
        )}
      </div>

      {/* Content */}
      <div className="flex-1 pb-5">
        <div className={`
          rounded-xl border p-4 transition-all duration-300
          ${isRunning   ? `${step.bgColor} ${step.borderColor} shadow-sm` : ''}
          ${isCompleted ? 'bg-green-50/40 border-green-100' : ''}
          ${isRevision  ? 'bg-amber-50 border-amber-200'   : ''}
          ${status === StepStatus.PENDING ? 'bg-gray-50 border-gray-100' : ''}
          ${status === StepStatus.FAILED  ? 'bg-red-50  border-red-100'  : ''}
        `}>

          {/* Top row: icon + name + status badge */}
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="text-xl flex-shrink-0">{step.icon}</span>
              <div className="min-w-0">
                <h4 className={`text-sm font-semibold truncate ${
                  status === StepStatus.PENDING ? 'text-gray-400' : 'text-gray-900'
                }`}>
                  {step.label}
                </h4>
                <p className="text-xs text-gray-400 truncate">{step.description}</p>
              </div>
            </div>

            <div className="flex items-center gap-2 flex-shrink-0">
              {elapsed != null && isCompleted && (
                <span className="text-xs text-gray-400">⏱ {formatDuration(elapsed)}</span>
              )}
              {isRevision && revisionIteration > 0 && (
                <span className="text-xs font-bold text-amber-700 bg-amber-100 px-2 py-0.5 rounded-full">
                  #{revisionIteration}
                </span>
              )}
              <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${cfg.labelClass}`}>
                {cfg.label}
              </span>
            </div>
          </div>

          {/* Running: animated progress bar */}
          {isRunning && (
            <div className="mt-3 h-1.5 w-full bg-gray-100 rounded-full overflow-hidden">
              <div className="h-full rounded-full bg-gradient-to-r from-brand-400 to-brand-600
                              animate-[shimmer_1.5s_ease-in-out_infinite]" />
            </div>
          )}

          {/* Completed: summary + output preview */}
          {isCompleted && (summary || outputPreview) && (
            <div className="mt-2.5 space-y-1.5 animate-fade-in">
              {summary && (
                <p className="text-xs text-gray-600">{summary}</p>
              )}
              {outputPreview && (
                <div className="mt-1.5 rounded-lg bg-gray-900 px-3 py-2 text-xs font-mono
                                text-green-400 max-h-20 overflow-hidden relative">
                  <pre className="whitespace-pre-wrap break-all line-clamp-4">
                    {outputPreview}
                  </pre>
                  <div className="absolute bottom-0 left-0 right-0 h-5
                                  bg-gradient-to-t from-gray-900 to-transparent" />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}