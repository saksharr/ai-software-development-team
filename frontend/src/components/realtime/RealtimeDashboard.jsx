/**
 * RealtimeDashboard — shows live pipeline progress.
 */

import { useRealtimeGeneration, GenPhase } from '../../hooks/useRealtimeGeneration';
import { AGENT_LABELS, ALL_AGENTS } from '../../utils/constants';

function formatElapsed(seconds) {
  if (seconds < 60) return `${seconds}s`;
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}m ${s}s`;
}

function AgentStep({ agentKey, isCompleted, isCurrent, isFailed }) {
  const info = AGENT_LABELS[agentKey] || { label: agentKey, icon: '🔄', color: 'gray' };

  let statusIcon = '⏳';
  let bgClass    = 'bg-gray-50 border-gray-200 text-gray-400';

  if (isCompleted) {
    statusIcon = '✅';
    bgClass    = 'bg-green-50 border-green-200 text-green-700';
  } else if (isCurrent && !isFailed) {
    statusIcon = '⚙️';
    bgClass    = 'bg-blue-50 border-blue-300 text-blue-700 animate-pulse';
  } else if (isFailed && isCurrent) {
    statusIcon = '❌';
    bgClass    = 'bg-red-50 border-red-200 text-red-700';
  }

  return (
    <div className={`flex items-center gap-3 p-3 rounded-lg border transition-all ${bgClass}`}>
      <span className="text-xl">{info.icon}</span>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate">{info.label}</p>
        <p className="text-xs opacity-70">
          {isCompleted ? 'Completed' : isCurrent ? 'Running...' : 'Waiting'}
        </p>
      </div>
      <span className="text-lg">{statusIcon}</span>
    </div>
  );
}

export default function RealtimeDashboard({ onCancel }) {
  const {
    phase,
    wsState,
    elapsed,
    currentAgent,
    completedAgents,
    progressPct,
    revisionIteration,
    error,
    events,
    projectId,
  } = useRealtimeGeneration();

  const isFailed   = phase === GenPhase.FAILED;
  const isComplete = phase === GenPhase.COMPLETED;
  const isRevision = phase === GenPhase.REVISION;

  // Status label
  let statusLabel = 'Preparing pipeline...';
  let statusColor = 'text-blue-600';
  if (isComplete) {
    statusLabel = '✅ Generation Complete!';
    statusColor = 'text-green-600';
  } else if (isFailed) {
    statusLabel = '❌ Generation Failed';
    statusColor = 'text-red-600';
  } else if (isRevision) {
    statusLabel = `🔄 Revision Pass ${revisionIteration} — Fixing bugs...`;
    statusColor = 'text-amber-600';
  } else if (currentAgent) {
    const info = AGENT_LABELS[currentAgent];
    statusLabel = `${info?.icon || '⚙️'} ${info?.label || currentAgent} working...`;
  }

  // Recent log events
  const recentEvents = events.slice(-6).reverse();

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="card p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">
              AI Pipeline Running
            </h2>
            <p className={`text-sm font-medium mt-0.5 ${statusColor}`}>
              {statusLabel}
            </p>
          </div>
          <div className="text-right">
            <p className="text-2xl font-mono font-bold text-gray-700">
              {formatElapsed(elapsed)}
            </p>
            <p className="text-xs text-gray-400">elapsed</p>
          </div>
        </div>

        {/* Progress bar */}
        <div className="mb-1 flex justify-between text-xs text-gray-500">
          <span>{completedAgents.length} of 5 agents complete</span>
          <span>{Math.round(progressPct)}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-700 ${
              isFailed   ? 'bg-red-500'   :
              isComplete ? 'bg-green-500' :
              isRevision ? 'bg-amber-500' :
              'bg-brand-500'
            }`}
            style={{ width: `${progressPct}%` }}
          />
        </div>

        {/* WS status + revision badge */}
        <div className="flex items-center gap-3 mt-3">
          <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
            wsState === 'open'
              ? 'bg-green-100 text-green-700'
              : 'bg-gray-100 text-gray-500'
          }`}>
            {wsState === 'open' ? '🟢 Live' : '⚪ Connecting...'}
          </span>

          {revisionIteration > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 font-medium">
              🔄 Revision {revisionIteration}
            </span>
          )}

          {projectId && (
            <span className="text-xs text-gray-400 font-mono truncate">
              {projectId.slice(0, 30)}...
            </span>
          )}
        </div>
      </div>

      {/* Agent steps */}
      <div className="card p-5">
        <h3 className="text-sm font-semibold text-gray-700 mb-3 uppercase tracking-wide">
          Pipeline Stages
        </h3>
        <div className="space-y-2">
          {ALL_AGENTS.map((agentKey) => (
            <AgentStep
              key={agentKey}
              agentKey={agentKey}
              isCompleted={completedAgents.includes(agentKey)}
              isCurrent={currentAgent === agentKey}
              isFailed={isFailed}
            />
          ))}
        </div>
      </div>

      {/* Live event log */}
      {recentEvents.length > 0 && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-3 uppercase tracking-wide">
            Live Events
          </h3>
          <div className="space-y-1.5">
            {recentEvents.map((ev, i) => (
              <div
                key={i}
                className="text-xs text-gray-600 flex items-start gap-2 font-mono"
              >
                <span className="text-gray-400 shrink-0">
                  {new Date(ev.timestamp).toLocaleTimeString()}
                </span>
                <span className="text-gray-500 shrink-0">
                  [{ev.agent || ev.event_type}]
                </span>
                <span className="truncate">
                  {ev.message || ev.event_type}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Error display */}
      {isFailed && error && (
        <div className="card p-5 bg-red-50 border-red-200">
          <h3 className="text-sm font-semibold text-red-800 mb-2">
            ❌ Error Details
          </h3>
          <p className="text-sm text-red-700 font-mono break-all">{error}</p>
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-3">
        {(isFailed || isComplete) && (
          <button
            onClick={onCancel}
            className="flex-1 py-2.5 rounded-lg font-medium text-sm
                       bg-white border border-gray-300 text-gray-700
                       hover:bg-gray-50 transition-colors"
          >
            ← Start New Project
          </button>
        )}
        {!isFailed && !isComplete && (
          <button
            onClick={onCancel}
            className="flex-1 py-2.5 rounded-lg font-medium text-sm
                       bg-white border border-gray-300 text-gray-700
                       hover:bg-gray-50 transition-colors"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}