/**
 * Utility formatting functions — complete version.
 */

/**
 * Format seconds into a human-readable duration string.
 * @param {number|null} seconds
 * @returns {string}
 */
export function formatDuration(seconds) {
  if (seconds == null || seconds < 0) return '—';
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const mins = Math.floor(seconds / 60);
  const secs = Math.round(seconds % 60);
  return `${mins}m ${secs}s`;
}

/**
 * Format byte count into a human-readable size string.
 * @param {number} bytes
 * @returns {string}  e.g. '12.4 KB'
 */
export function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  let idx = 0;
  let size = bytes;
  while (size >= 1024 && idx < units.length - 1) {
    size /= 1024;
    idx++;
  }
  return `${size.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

/**
 * Format a number with thousands separators.
 * @param {number} n
 * @returns {string}
 */
export function formatNumber(n) {
  if (n == null) return '—';
  return n.toLocaleString();
}

/**
 * Estimate word count from a string.
 * @param {string} text
 * @returns {number}
 */
export function estimateWordCount(text) {
  if (!text) return 0;
  return text
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;
}

/**
 * Estimate line count from a string.
 * @param {string} text
 * @returns {number}
 */
export function estimateLineCount(text) {
  if (!text) return 0;
  return text.split('\n').length;
}

/**
 * Format an ISO timestamp into a locale date-time string.
 * @param {string|null} iso
 * @returns {string}
 */
export function formatTimestamp(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

/**
 * Truncate a string with an ellipsis.
 * @param {string} str
 * @param {number} max
 * @returns {string}
 */
export function truncate(str, max = 100) {
  if (!str) return '';
  return str.length > max ? `${str.slice(0, max)}…` : str;
}

/**
 * Convert a pipeline status string to a display label.
 * @param {string} status
 * @returns {string}
 */
export function formatStatus(status) {
  const map = {
    pending:             'Pending',
    running:             'Running',
    completed:           'Completed',
    completed_with_bugs: 'Completed (with bugs)',
    failed:              'Failed',
  };
  return map[status] || status;
}