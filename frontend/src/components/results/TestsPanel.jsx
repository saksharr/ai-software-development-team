import AgentSection from './AgentSection';
import { AGENT_META } from '../../utils/constants';

/**
 * @param {{ data: { test_files: Array, potential_bugs: Array, severe_bug_count: number } }} props
 */
export default function TestsPanel({ data }) {
  if (!data) return null;
  const meta = AGENT_META.tests;

  // Concatenate all test file contents for display
  const allContent = data.test_files
    ?.map(
      (f) =>
        `# ── ${f.file_path} ──\n# ${f.description || ''}\n\n${f.content}`,
    )
    .join('\n\n');

  return (
    <div className="space-y-4 animate-slide-up">
      <AgentSection
        title={meta.label}
        icon={meta.icon}
        content={allContent}
        language="python"
        bgClass={meta.bgColor}
        borderClass={meta.borderColor}
        badge={
          <span className="text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">
            {data.test_files?.length || 0} file(s)
          </span>
        }
      />

      {/* Bug report table */}
      {data.potential_bugs?.length > 0 && (
        <div className="card p-5">
          <h4 className="section-heading mb-3">
            🐛 Potential Bugs ({data.potential_bugs.length})
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-gray-500 uppercase tracking-wider border-b">
                  <th className="pb-2 pr-4">Severity</th>
                  <th className="pb-2 pr-4">File</th>
                  <th className="pb-2 pr-4">Description</th>
                  <th className="pb-2">Suggestion</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {data.potential_bugs.map((bug, i) => (
                  <tr key={i}>
                    <td className="py-2 pr-4">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
                          bug.severity === 'critical'
                            ? 'bg-red-100 text-red-700'
                            : bug.severity === 'high'
                              ? 'bg-orange-100 text-orange-700'
                              : bug.severity === 'medium'
                                ? 'bg-amber-100 text-amber-700'
                                : 'bg-gray-100 text-gray-600'
                        }`}
                      >
                        {bug.severity}
                      </span>
                    </td>
                    <td className="py-2 pr-4 font-mono text-xs text-gray-600">
                      {bug.file}
                    </td>
                    <td className="py-2 pr-4 text-gray-700">
                      {bug.description}
                    </td>
                    <td className="py-2 text-gray-500">{bug.suggestion}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}