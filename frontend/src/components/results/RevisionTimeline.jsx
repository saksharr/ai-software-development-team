/**
 * Vertical timeline showing the bug-fix revision history.
 * @param {{ history: Array }} props
 */
export default function RevisionTimeline({ history }) {
  if (!history || history.length === 0) return null;

  return (
    <div className="card p-5">
      <h3 className="section-heading mb-4">
        🔄 Revision History
      </h3>
      <ol className="relative border-l-2 border-brand-200 ml-3 space-y-6">
        {history.map((record, idx) => (
          <li key={idx} className="ml-6">
            <span className="absolute -left-[11px] flex h-5 w-5 items-center justify-center rounded-full bg-brand-600 text-white text-xs font-bold ring-4 ring-white">
              {record.iteration}
            </span>
            <div className="bg-gray-50 rounded-lg p-3 border border-gray-200">
              <p className="text-sm font-medium text-gray-900">
                Revision #{record.iteration}
              </p>
              <p className="text-xs text-gray-500 mt-0.5">
                {record.triggered_by || 'Severe bugs detected'}
              </p>
              <div className="flex gap-3 mt-2 text-xs">
                <span className="text-red-600">
                  🔴 {record.severe_bug_count} severe
                </span>
                <span className="text-amber-600">
                  🟡 {record.medium_bug_count} medium
                </span>
                <span className="text-gray-500">
                  ⚪ {record.low_bug_count} low
                </span>
              </div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}