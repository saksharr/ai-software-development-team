import { formatStatus } from '../../utils/formatters';

const VARIANTS = {
  pending:             'bg-gray-100  text-gray-700   ring-gray-300',
  running:             'bg-blue-50   text-blue-700   ring-blue-300  animate-pulse-slow',
  completed:           'bg-green-50  text-green-700  ring-green-300',
  completed_with_bugs: 'bg-amber-50  text-amber-700  ring-amber-300',
  failed:              'bg-red-50    text-red-700    ring-red-300',
};

/**
 * Small pill badge showing pipeline status.
 * @param {{ status: string }} props
 */
export default function StatusBadge({ status }) {
  const classes = VARIANTS[status] || VARIANTS.pending;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ring-1 ring-inset ${classes}`}
    >
      {formatStatus(status)}
    </span>
  );
}