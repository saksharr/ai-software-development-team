/**
 * SVG circular progress ring.
 * @param {{ pct: number, size?: number, stroke?: number, color?: string }} props
 */
export default function ProgressRing({
  pct = 0,
  size = 80,
  stroke = 7,
  color = '#4f46e5',
}) {
  const r        = (size - stroke) / 2;
  const circ     = 2 * Math.PI * r;
  const offset   = circ - (Math.min(pct, 100) / 100) * circ;
  const center   = size / 2;

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        {/* Track */}
        <circle
          cx={center} cy={center} r={r}
          fill="none" stroke="#e5e7eb" strokeWidth={stroke}
        />
        {/* Progress */}
        <circle
          cx={center} cy={center} r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 0.6s ease' }}
        />
      </svg>
      <span className="absolute text-base font-bold text-gray-900">
        {Math.round(pct)}%
      </span>
    </div>
  );
}