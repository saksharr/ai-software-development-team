/**
 * PipelineWebSocket — robust WebSocket client with:
 *   • Automatic reconnection (exponential backoff, max 5 attempts)
 *   • Heartbeat ping every 30 s to keep the connection alive
 *   • Typed event dispatching
 *   • Connection status callbacks
 */

const WS_BASE =
  import.meta.env.VITE_WS_URL ||
  `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${
    window.location.host
  }`;

const HEARTBEAT_MS     = 30_000;
const MAX_RECONNECTS   = 5;
const BASE_BACKOFF_MS  = 1_000;

export const WsReadyState = {
  CONNECTING:  'connecting',
  OPEN:        'open',
  CLOSED:      'closed',
  RECONNECTING:'reconnecting',
};

export class PipelineWebSocket {
  /** @type {WebSocket | null} */
  #ws              = null;
  #projectId       = '';
  #onEvent         = (_ev) => {};
  #onStateChange   = (_state) => {};
  #reconnectCount  = 0;
  #reconnectTimer  = null;
  #heartbeatTimer  = null;
  #closed          = false;
  #readyState      = WsReadyState.CLOSED;

  /**
   * Open a connection for a pipeline project.
   *
   * @param {string}   projectId
   * @param {(event: object) => void} onEvent
   * @param {(state: string) => void} [onStateChange]
   */
  connect(projectId, onEvent, onStateChange = () => {}) {
    this.disconnect();
    this.#projectId     = projectId;
    this.#onEvent       = onEvent;
    this.#onStateChange = onStateChange;
    this.#closed        = false;
    this.#reconnectCount= 0;
    this.#open();
  }

  /** Permanently close the connection. */
  disconnect() {
    this.#closed = true;
    this.#clearTimers();
    if (this.#ws) {
      this.#ws.close(1000, 'Client disconnect');
      this.#ws = null;
    }
    this.#setState(WsReadyState.CLOSED);
  }

  /** @returns {boolean} */
  get isOpen() {
    return this.#ws?.readyState === WebSocket.OPEN;
  }

  // ── Private ──────────────────────────────────────────────────────

  #open() {
    const url = `${WS_BASE}/ws/pipeline/${this.#projectId}`;
    this.#setState(
      this.#reconnectCount > 0 ? WsReadyState.RECONNECTING : WsReadyState.CONNECTING
    );

    console.debug('[WS] Opening →', url);
    this.#ws = new WebSocket(url);

    this.#ws.onopen = () => {
      console.debug('[WS] Open');
      this.#reconnectCount = 0;
      this.#setState(WsReadyState.OPEN);
      this.#startHeartbeat();
    };

    this.#ws.onmessage = ({ data }) => {
      let event;
      try {
        event = JSON.parse(data);
      } catch {
        console.warn('[WS] Non-JSON:', data);
        return;
      }
      this.#onEvent(event);
    };

    this.#ws.onerror = (err) => {
      console.error('[WS] Error:', err);
    };

    this.#ws.onclose = (ev) => {
      console.debug('[WS] Closed', ev.code, ev.reason);
      this.#clearHeartbeat();
      if (!this.#closed && this.#reconnectCount < MAX_RECONNECTS) {
        const delay = Math.min(BASE_BACKOFF_MS * 2 ** this.#reconnectCount, 16_000);
        this.#reconnectCount++;
        console.debug(`[WS] Reconnect #${this.#reconnectCount} in ${delay}ms`);
        this.#setState(WsReadyState.RECONNECTING);
        this.#reconnectTimer = setTimeout(() => this.#open(), delay);
      } else {
        this.#setState(WsReadyState.CLOSED);
      }
    };
  }

  #startHeartbeat() {
    this.#heartbeatTimer = setInterval(() => {
      if (this.isOpen) {
        this.#ws.send(JSON.stringify({ event_type: 'ping' }));
      }
    }, HEARTBEAT_MS);
  }

  #clearHeartbeat() {
    if (this.#heartbeatTimer) {
      clearInterval(this.#heartbeatTimer);
      this.#heartbeatTimer = null;
    }
  }

  #clearTimers() {
    this.#clearHeartbeat();
    if (this.#reconnectTimer) {
      clearTimeout(this.#reconnectTimer);
      this.#reconnectTimer = null;
    }
  }

  #setState(state) {
    this.#readyState = state;
    this.#onStateChange(state);
  }
}

/** Module-level singleton. */
export const pipelineWs = new PipelineWebSocket();