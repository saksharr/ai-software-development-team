import { formatDuration } from '../../utils/formatters';

/**
 * Horizontal bar showing key pipeline metrics.
 * @param {{ metrics: object }} props
 */
export default function MetricsBar({ metrics }) {
  if (!metrics) return null;

  const items = [
    { label: 'Time',      value: formatDuration(metrics.total_elapsed_seconds), icon: '⏱️' },
    { label: 'Files',     value: metrics.total_files_generated,                 icon: '📄' },
    { label: 'Tests',     value: metrics.total_test_files,                      icon: '🧪' },
    { label: 'Docs',      value: metrics.total_doc_files,                       icon: '📖' },
    { label: 'Bugs',      value: metrics.total_bugs_found,                      icon: '🐛' },
    { label: 'Revisions', value: metrics.revision_iterations,                   icon: '🔄' },
  ];

  return (
    <div className="grid grid-cols-3 sm:grid-cols-6 gap-3">
      {items.map((item) => (
        <div
          key={item.label}
          className="bg-white rounded-xl border border-gray-200 p-3 text-center"
        >
          <span className="text-lg">{item.icon}</span>
          <p className="text-lg font-bold text-gray-900 mt-1">{item.value}</p>
          <p className="text-xs text-gray-500">{item.label}</p>
        </div>
      ))}
    </div>
  );
}