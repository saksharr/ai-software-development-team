import { formatBytes } from '../../utils/formatters';

/**
 * Thin animated progress / status strip below a download card.
 *
 * @param {{
 *   downloadState: string,
 *   bytes?: number,
 *   error?: string,
 * }} props
 */
export default function DownloadProgress({ downloadState, bytes, error }) {
  if (downloadState === 'idle') return null;

  return (
    <div className="mt-3 animate-fade-in">
      {downloadState === 'downloading' && (
        <div className="w-full h-1.5 bg-gray-100 rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-brand-400 to-brand-600 rounded-full animate-[progress_1.5s_ease-in-out_infinite]" />
        </div>
      )}

      {downloadState === 'done' && (
        <div className="flex items-center gap-1.5 text-xs text-green-600">
          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
          Saved to Downloads
          {bytes > 0 && (
            <span className="text-gray-400 ml-1">({formatBytes(bytes)})</span>
          )}
        </div>
      )}

      {downloadState === 'error' && (
        <p className="text-xs text-red-600 flex items-center gap-1">
          <span>⚠️</span>
          {error || 'Download failed — click Retry'}
        </p>
      )}
    </div>
  );
}