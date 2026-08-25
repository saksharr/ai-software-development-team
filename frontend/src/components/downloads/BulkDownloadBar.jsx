/**
 * Sticky top bar with a "Download All" button and completion indicator.
 *
 * @param {{
 *   totalDownloaded: number,
 *   total: number,
 *   isBulkDownloading: boolean,
 *   hasErrors: boolean,
 *   onDownloadAll: () => void,
 *   onRetryFailed: () => void,
 * }} props
 */
export default function BulkDownloadBar({
  totalDownloaded,
  total,
  isBulkDownloading,
  hasErrors,
  onDownloadAll,
  onRetryFailed,
}) {
  const allDone = totalDownloaded === total;

  return (
    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3
                    bg-white border border-gray-200 rounded-xl px-5 py-4 shadow-sm">
      {/* Left: completion status */}
      <div className="flex items-center gap-3">
        <div className="flex -space-x-1">
          {Array.from({ length: total }).map((_, i) => (
            <span
              key={i}
              className={`flex h-6 w-6 items-center justify-center rounded-full text-xs
                          ring-2 ring-white transition-colors duration-300 ${
                i < totalDownloaded
                  ? 'bg-green-500 text-white'
                  : 'bg-gray-200 text-gray-400'
              }`}
            >
              {i < totalDownloaded ? '✓' : ''}
            </span>
          ))}
        </div>
        <div>
          <p className="text-sm font-semibold text-gray-900">
            {allDone
              ? '🎉 All files downloaded!'
              : `${totalDownloaded} of ${total} files downloaded`}
          </p>
          {hasErrors && (
            <p className="text-xs text-red-600 mt-0.5">
              Some files failed to download
            </p>
          )}
        </div>
      </div>

      {/* Right: action buttons */}
      <div className="flex items-center gap-2">
        {hasErrors && !isBulkDownloading && (
          <button
            onClick={onRetryFailed}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg
                       text-sm font-medium text-red-700 bg-red-50 border border-red-200
                       hover:bg-red-100 transition-colors"
          >
            🔄 Retry Failed
          </button>
        )}

        <button
          onClick={onDownloadAll}
          disabled={isBulkDownloading || allDone}
          className={`
            inline-flex items-center gap-2 px-5 py-2 rounded-lg
            font-semibold text-sm transition-all duration-200
            focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2
            disabled:cursor-not-allowed disabled:opacity-60
            ${allDone
              ? 'bg-green-100 text-green-700 border border-green-300'
              : 'bg-brand-600 hover:bg-brand-700 text-white shadow-sm hover:shadow-md'}
          `}
        >
          {isBulkDownloading ? (
            <>
              <span className="h-4 w-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Downloading…
            </>
          ) : allDone ? (
            <>✓ All Downloaded</>
          ) : (
            <>
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Download All
            </>
          )}
        </button>
      </div>
    </div>
  );
}