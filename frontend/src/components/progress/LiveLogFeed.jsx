import { useRef, useEffect, useState } from 'react';

/**
 * Scrolling event log showing live pipeline events.
 *
 * @param {{ events: object[] }} props
 */
export default function LiveLogFeed({ events }) {
  const [isOpen, setIsOpen] = useState(false);
  const endRef = useRef(null);

  // Auto-scroll to the newest event when open
  useEffect(() => {
    if (isOpen && endRef.current) {
      endRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [events.length, isOpen]);

  if (!events || events.length === 0) return null;

  // Only show the last 50 events to prevent memory issues
  const visibleEvents = events.slice(-50);

  const typeColors = {
    pipeline_start:     'text-blue-500',
    agent_start:        'text-brand-600',
    agent_end:          'text-green-600',
    error:              'text-red-600',
    bugs_classified:    'text-amber-600',
    revision_triggered: 'text-orange-600',
    revision_skipped:   'text-gray-500',
    pipeline_end:       'text-blue-600',
    _ws_connected:      'text-gray-400',
  };

  return (
    <div className="card overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-5 py-3 bg-gray-50 hover:bg-gray-100 transition-colors"
      >
        <span className="text-sm font-medium text-gray-700 flex items-center gap-2">
          📡 Live Event Log
          <span className="text-xs text-gray-400">({events.length})</span>
        </span>
        <span className={`text-gray-400 transition-transform ${isOpen ? 'rotate-180' : ''}`}>
          ▾
        </span>
      </button>

      {isOpen && (
        <div className="max-h-64 overflow-y-auto custom-scrollbar bg-gray-900 p-4 font-mono text-xs leading-relaxed">
          {visibleEvents.map((ev, idx) => {
            const color = typeColors[ev.event_type] || 'text-gray-400';
            const ts = ev.timestamp
              ? new Date(ev.timestamp).toLocaleTimeString()
              : '';
            return (
              <div key={idx} className="flex gap-3 py-0.5">
                <span className="text-gray-600 flex-shrink-0 w-20">{ts}</span>
                <span className={`flex-shrink-0 w-36 ${color}`}>
                  [{ev.event_type}]
                </span>
                <span className="text-gray-300 break-all">{ev.message}</span>
              </div>
            );
          })}
          <div ref={endRef} />
        </div>
      )}
    </div>
  );
}