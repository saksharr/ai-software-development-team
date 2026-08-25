/**
 * Animated download / retry / success button.
 *
 * @param {{
 *   downloadState: 'idle'|'downloading'|'done'|'error',
 *   onClick: () => void,
 *   label?: string,
 *   compact?: boolean,
 * }} props
 */
export default function DownloadButton({
  downloadState,
  onClick,
  label = 'Download',
  compact = false,
}) {
  const configs = {
    idle: {
      classes: 'bg-brand-600 hover:bg-brand-700 text-white shadow-sm hover:shadow-md',
      icon: (
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round"
            d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
        </svg>
      ),
      text: label,
      disabled: false,
    },
    downloading: {
      classes: 'bg-brand-400 cursor-wait text-white',
      icon: (
        <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      ),
      text: 'Downloading…',
      disabled: true,
    },
    done: {
      classes: 'bg-green-600 hover:bg-green-700 text-white shadow-sm',
      icon: (
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      ),
      text: 'Downloaded',
      disabled: false,
    },
    error: {
      classes: 'bg-red-600 hover:bg-red-700 text-white shadow-sm',
      icon: (
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round"
            d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
      ),
      text: 'Retry',
      disabled: false,
    },
  };

  const cfg = configs[downloadState] || configs.idle;

  return (
    <button
      onClick={onClick}
      disabled={cfg.disabled}
      className={`
        inline-flex items-center justify-center gap-2 rounded-lg font-semibold
        transition-all duration-200 focus:outline-none focus:ring-2
        focus:ring-brand-500 focus:ring-offset-2
        disabled:opacity-70 disabled:cursor-not-allowed
        ${compact ? 'px-3 py-1.5 text-xs' : 'px-4 py-2 text-sm'}
        ${cfg.classes}
      `}
    >
      {cfg.icon}
      {!compact && cfg.text}
    </button>
  );
}