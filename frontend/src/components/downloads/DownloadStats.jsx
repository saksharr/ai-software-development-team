import { formatBytes } from '../../utils/formatters';
import { ARTIFACT_DEFINITIONS } from '../../utils/constants';

/**
 * Metrics summary row at the top of the Download Center.
 *
 * @param {{
 *   artifacts: object[],
 *   totalDownloaded: number,
 *   downloadBytes: Record<string, number>,
 * }} props
 */
export default function DownloadStats({ artifacts, totalDownloaded, downloadBytes }) {
  const totalServerBytes = artifacts.reduce(
    (sum, a) => sum + (a.file_size_bytes || 0),
    0,
  );
  const totalClientBytes = Object.values(downloadBytes).reduce(
    (sum, b) => sum + (b || 0),
    0,
  );

  const stats = [
    {
      label: 'Files Available',
      value: ARTIFACT_DEFINITIONS.length,
      icon: '📁',
      sub: 'artifacts',
    },
    {
      label: 'Downloaded',
      value: totalDownloaded,
      icon: '✅',
      sub: `of ${ARTIFACT_DEFINITIONS.length}`,
    },
    {
      label: 'Total Size',
      value: formatBytes(totalServerBytes || totalClientBytes),
      icon: '💾',
      sub: 'all files',
    },
    {
      label: 'Formats',
      value: '2',
      icon: '🗂️',
      sub: '.md + .py',
    },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className="bg-white rounded-xl border border-gray-200 px-4 py-3 text-center"
        >
          <span className="text-xl block">{stat.icon}</span>
          <p className="text-xl font-bold text-gray-900 mt-1">{stat.value}</p>
          <p className="text-xs font-medium text-gray-600">{stat.label}</p>
          <p className="text-[10px] text-gray-400">{stat.sub}</p>
        </div>
      ))}
    </div>
  );
}