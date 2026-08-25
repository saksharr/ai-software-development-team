import { AGENT_META } from '../../utils/constants';
import { getArtifactDownloadUrl } from '../../api/axiosClient';

const DOWNLOAD_TYPES = [
  { type: 'requirements', file: 'requirements.md' },
  { type: 'architecture', file: 'architecture.md' },
  { type: 'code',         file: 'generated_code.py' },
  { type: 'tests',        file: 'tests.py' },
  { type: 'readme',       file: 'README.md' },
];

/**
 * Card with download links for all 5 canonical artifacts.
 * @param {{ projectId: string }} props
 */
export default function ArtifactDownloads({ projectId }) {
  if (!projectId) return null;

  return (
    <div className="card p-5">
      <h3 className="section-heading mb-4">📥 Download Artifacts</h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {DOWNLOAD_TYPES.map(({ type, file }) => {
          const meta = AGENT_META[type === 'readme' ? 'documentation' : type];
          return (
            <a
              key={type}
              href={getArtifactDownloadUrl(projectId, type)}
              download={file}
              className="flex items-center gap-3 p-3 rounded-lg border border-gray-200
                         bg-white hover:border-brand-300 hover:bg-brand-50/50
                         transition-all group"
            >
              <span className="text-xl">{meta?.icon || '📄'}</span>
              <div className="min-w-0">
                <p className="text-sm font-medium text-gray-900 group-hover:text-brand-700 truncate">
                  {file}
                </p>
                <p className="text-xs text-gray-500">{meta?.label || type}</p>
              </div>
            </a>
          );
        })}
      </div>
    </div>
  );
}