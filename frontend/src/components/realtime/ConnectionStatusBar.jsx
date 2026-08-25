import { WsReadyState } from '../../api/websocket';

const STATE_CONFIG = {
  [WsReadyState.OPEN]:        { dot: 'bg-green-400', label: 'Live',         text: 'text-green-700', bg: 'bg-green-50  border-green-200' },
  [WsReadyState.CONNECTING]:  { dot: 'bg-amber-400 animate-pulse', label: 'Connecting…', text: 'text-amber-700', bg: 'bg-amber-50  border-amber-200' },
  [WsReadyState.RECONNECTING]:{ dot: 'bg-amber-400 animate-pulse', label: 'Reconnecting…',text:'text-amber-700', bg: 'bg-amber-50  border-amber-200' },
  [WsReadyState.CLOSED]:      { dot: 'bg-gray-400',  label: 'Disconnected', text: 'text-gray-600',  bg: 'bg-gray-50   border-gray-200' },
};

/**
 * Slim bar showing the WebSocket connection health.
 * @param {{ wsState: string }} props
 */
export default function ConnectionStatusBar({ wsState }) {
  const cfg = STATE_CONFIG[wsState] || STATE_CONFIG[WsReadyState.CLOSED];

  return (
    <div className={`flex items-center gap-2 px-4 py-2 rounded-lg border text-xs font-medium ${cfg.bg} ${cfg.text}`}>
      <span className={`h-2 w-2 rounded-full flex-shrink-0 ${cfg.dot}`} />
      <span>WebSocket: {cfg.label}</span>
      {wsState === WsReadyState.OPEN && (
        <span className="ml-auto text-green-500 text-[10px] tracking-wide uppercase">
          ● receiving events
        </span>
      )}
    </div>
  );
}