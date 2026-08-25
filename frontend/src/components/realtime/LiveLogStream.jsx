import { useEffect, useRef, useState } from 'react';

const LEVEL_STYLES = {
  info:    { dot: 'bg-blue-400',  text: 'text-blue-300'  },
  warning: { dot: 'bg-amber-400', text: 'text-amber-300' },
  error:   { dot: 'bg-red-400',   text: 'text-red-300'   },
  debug:   { dot: 'bg-gray-500',  text: 'text-gray-500'  },
};

/**
 * Scrolling log stream with level filtering and auto-scroll.
 *
 * @param {{ logLines: object[], maxVisible?: number }} props
 */
export default function LiveLogStream({ logLines = [], maxVisible = 200 }) {
  const [filter, setFilter]       = useState('all');
  const [autoScroll, setAutoScroll] = useState(true);
  const [isOpen, setIsOpen]       = useState(true);
  const endRef = useRef(null);

  const filtered = logLines
    .slice(-maxVisible)
    .filter((l) => filter === 'all' || l.level === filter);

  useEffect(() => {
    if (autoScroll && isOpen && endRef.current) {
      endRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [filtered.length, autoScroll, isOpen]);

  const FILTERS = ['all', 'info', 'warning', 'error', 'debug'];

  return (
    <div className="card overflow-hidden">
      {/* Toggle header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-5 py-3
                   bg-gray-900 hover:bg-gray-800 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="text-green-400 font-mono text-sm">$ live log</span>
          <span className="text-gray-500 text-xs">({logLines.length} lines)</span>
          {logLines.length > 0 && (
            <span className="flex h-2 w-2 rounded-full bg-green-400 animate-pulse" />
          )}
        </div>
        <span className={`text-gray-500 transition-transform ${isOpen ? 'rotate-180' : ''}`}>
          ▾
        </span>
      </button>

      {isOpen && (
        <>
          {/* Filter bar */}
          <div className="flex items-center gap-2 px-4 py-2 bg-gray-800 border-b border-gray-700">
            <span className="text-xs text-gray-500 mr-1">Filter:</span>
            {FILTERS.map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-2.5 py-0.5 rounded text-xs font-medium transition-colors ${
                  filter === f
                    ? 'bg-gray-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                {f}
              </button>
            ))}
            <label className="ml-auto flex items-center gap-1.5 text-xs text-gray-400 cursor-pointer">
              <input
                type="checkbox"
                checked={autoScroll}
                onChange={(e) => setAutoScroll(e.target.checked)}
                className="h-3 w-3 accent-brand-500"
              />
              Auto-scroll
            </label>
          </div>

          {/* Log body */}
          <div className="max-h-64 overflow-y-auto custom-scrollbar bg-gray-950 p-3 font-mono text-xs leading-relaxed">
            {filtered.length === 0 ? (
              <p className="text-gray-600 py-4 text-center">
                {logLines.length === 0 ? 'Waiting for log output…' : 'No lines match this filter.'}
              </p>
            ) : (
              filtered.map((line, idx) => {
                const levelStyle = LEVEL_STYLES[line.level] || LEVEL_STYLES.info;
                const ts = line.timestamp
                  ? new Date(line.timestamp).toLocaleTimeString()
                  : '';

                return (
                  <div key={idx} className="flex gap-2 py-0.5 hover:bg-gray-900/50 px-1 rounded">
                    <span className="text-gray-600 w-20 flex-shrink-0 select-none">{ts}</span>
                    <span className={`flex-shrink-0 flex items-center`}>
                      <span className={`h-1.5 w-1.5 rounded-full ${levelStyle.dot} mr-1.5`} />
                    </span>
                    {line.agent && (
                      <span className="text-gray-500 w-24 flex-shrink-0 truncate">
                        [{line.agent}]
                      </span>
                    )}
                    <span className={`flex-1 break-all ${levelStyle.text}`}>
                      {line.text || line.message}
                    </span>
                  </div>
                );
              })
            )}
            <div ref={endRef} />
          </div>
        </>
      )}
    </div>
  );
}