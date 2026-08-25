import { ARTIFACT_DEFINITIONS } from '../../utils/constants';
import { formatBytes, estimateWordCount, estimateLineCount } from '../../utils/formatters';
import FileTypeIcon from './FileTypeIcon';
import DownloadButton from './DownloadButton';
import DownloadProgress from './DownloadProgress';

/**
 * Individual artifact download card.
 *
 * Shows file icon, metadata, feature highlights, and download + preview buttons.
 *
 * @param {{
 *   artifactKey: string,
 *   serverData: object | null,
 *   downloadState: string,
 *   downloadBytes: number,
 *   downloadError: string,
 *   onDownload: () => void,
 *   onPreview: () => void,
 * }} props
 */
export default function DownloadCard({
  artifactKey,
  serverData,
  downloadState,
  downloadBytes,
  downloadError,
  onDownload,
  onPreview,
}) {
  const def = ARTIFACT_DEFINITIONS.find((d) => d.key === artifactKey);
  if (!def) return null;

  const fileSize = serverData?.file_size_bytes || 0;
  const createdAt = serverData?.created_at
    ? new Date(serverData.created_at).toLocaleString()
    : null;

  /** Ring colour when the card is in "done" state. */
  const doneRing = downloadState === 'done'
    ? 'ring-2 ring-green-400 ring-offset-1'
    : '';

  return (
    <div
      className={`
        card flex flex-col h-full transition-all duration-300
        hover:shadow-lg hover:-translate-y-0.5
        ${doneRing}
      `}
    >
      {/* ── Gradient header strip ────────────────────────────── */}
      <div className={`bg-gradient-to-r ${def.gradient} px-5 py-4 rounded-t-xl`}>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <FileTypeIcon extension={def.extension} color={def.color} size="md" />
            <div>
              <h3 className="text-base font-bold text-white leading-tight">
                {def.displayName}
              </h3>
              <p className="text-xs text-white/75 font-mono mt-0.5">
                {def.fileName}
              </p>
            </div>
          </div>
          {/* Done badge */}
          {downloadState === 'done' && (
            <span className="flex-shrink-0 flex h-7 w-7 items-center justify-center
                             rounded-full bg-white/20 text-white text-sm">
              ✓
            </span>
          )}
        </div>
      </div>

      {/* ── Card body ────────────────────────────────────────── */}
      <div className="flex-1 p-5 space-y-4">
        {/* Description */}
        <p className="text-sm text-gray-600 leading-relaxed">
          {def.description}
        </p>

        {/* Feature highlights */}
        <ul className="space-y-1.5">
          {def.highlights.map((h) => (
            <li key={h} className="flex items-center gap-2 text-xs text-gray-700">
              <span className={`flex-shrink-0 h-4 w-4 rounded-full ${def.bgLight}
                               flex items-center justify-center`}>
                <svg className={`h-2.5 w-2.5 ${def.textColor}`} fill="currentColor" viewBox="0 0 8 8">
                  <path d="M2.3 6.73L.6 4.53c-.4-1.04.46-1.4 1.1-.8l1.1 1.4 3.4-3.8c.6-.63 1.6-.27 1.2.7l-4 4.6c-.43.5-.8.4-1.1.1z" />
                </svg>
              </span>
              {h}
            </li>
          ))}
        </ul>

        {/* File metadata */}
        {(fileSize > 0 || createdAt) && (
          <div className="flex items-center gap-3 pt-1 border-t border-gray-100">
            {fileSize > 0 && (
              <span className="text-xs text-gray-400">
                📦 {formatBytes(fileSize)}
              </span>
            )}
            {createdAt && (
              <span className="text-xs text-gray-400 truncate">
                🕐 {createdAt}
              </span>
            )}
          </div>
        )}

        {/* Agent label */}
        <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full
                         text-xs font-medium ${def.bgLight} ${def.textColor}
                         border ${def.borderColor}`}>
          🤖 {def.agentLabel}
        </div>
      </div>

      {/* ── Card footer ──────────────────────────────────────── */}
      <div className="px-5 pb-5 space-y-2.5">
        {/* Action buttons */}
        <div className="flex gap-2">
          <DownloadButton
            downloadState={downloadState}
            onClick={onDownload}
            label="Download"
          />
          <button
            onClick={onPreview}
            className="flex-1 btn-secondary text-sm justify-center"
          >
            <svg className="h-4 w-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
            Preview
          </button>
        </div>

        {/* Download progress / status */}
        <DownloadProgress
          downloadState={downloadState}
          bytes={downloadBytes}
          error={downloadError}
        />
      </div>
    </div>
  );
}