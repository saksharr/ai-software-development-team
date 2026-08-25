/**
 * Animated progress bar for the pipeline.
 * @param {{ progress: number, label?: string, showPercent?: boolean }} props
 */
export default function ProgressBar({
  progress = 0,
  label = '',
  showPercent = true,
}) {
  const clamped = Math.min(100, Math.max(0, progress));

  return (
    <div className="w-full">
      {(label || showPercent) && (
        <div className="flex justify-between items-center mb-1.5">
          {label && <span className="text-sm font-medium text-gray-700">{label}</span>}
          {showPercent && (
            <span className="text-sm font-semibold text-brand-600">
              {Math.round(clamped)}%
            </span>
          )}
        </div>
      )}
      <div className="w-full h-2.5 bg-gray-200 rounded-full overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-brand-500 to-brand-600 rounded-full transition-all duration-700 ease-out"
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}