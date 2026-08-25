import ProgressBar from '../common/ProgressBar';
import StatusBadge from '../common/StatusBadge';
import IterationBadge from './IterationBadge';
import { formatDuration } from '../../utils/formatters';

/**
 * Top bar showing overall pipeline status, progress, and metrics.
 *
 * @param {{
 *   pipelineStatus: string,
 *   progressPct: number,
 *   elapsed: number,
 *   revisionIteration: number,
 *   maxRevisions: number,
 *   severeBugCount: number,
 *   totalBugsFound: number,
 * }} props
 */
export default function PipelineHeader({
  pipelineStatus,
  progressPct,
  elapsed,
  revisionIteration,
  maxRevisions,
  severeBugCount,
  totalBugsFound,
}) {
  return (
    <div className="card p-5 space-y-4">
      {/* Status row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h2 className="text-lg font-bold text-gray-900">Pipeline Progress</h2>
          <StatusBadge status={pipelineStatus} />
          <IterationBadge current={revisionIteration} max={maxRevisions} />
        </div>
        <span className="text-sm text-gray-500">
          ⏱️ {formatDuration(elapsed)}
        </span>
      </div>

      {/* Progress bar */}
      <ProgressBar progress={progressPct} label="Overall Progress" />

      {/* Quick metrics */}
      {totalBugsFound > 0 && (
        <div className="flex items-center gap-4 text-xs">
          <span className="text-red-600 font-medium">
            🔴 {severeBugCount} severe bug{severeBugCount !== 1 ? 's' : ''}
          </span>
          <span className="text-gray-500">
            🐛 {totalBugsFound} total bug{totalBugsFound !== 1 ? 's' : ''} found
          </span>
        </div>
      )}
    </div>
  );
}