/**
 * Small badge showing the revision iteration count.
 *
 * @param {{ current: number, max: number }} props
 */
export default function IterationBadge({ current, max }) {
  if (current === 0) return null;

  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700 ring-1 ring-amber-300 animate-fade-in">
      🔄 Revision {current}/{max}
    </span>
  );
}