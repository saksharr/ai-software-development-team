import { formatDuration } from '../../utils/formatters';
import { StepStatus } from '../../utils/constants';

/**
 * Expandable detail row showing timing and summary for a completed step.
 *
 * @param {{ status: string, elapsed?: number, summary?: string }} props
 */
export default function AgentStepDetails({ status, elapsed, summary }) {
  if (status === StepStatus.PENDING) return null;

  return (
    <div className="mt-1.5 pl-1 animate-fade-in">
      <div className="flex items-center gap-3 text-xs text-gray-500">
        {elapsed != null && (
          <span className="flex items-center gap-1">
            ⏱️ {formatDuration(elapsed)}
          </span>
        )}
        {summary && (
          <span className="truncate max-w-xs" title={summary}>
            {summary}
          </span>
        )}
      </div>
    </div>
  );
}