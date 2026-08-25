/**
 * SVG-based file type icon that reflects the artifact's extension.
 *
 * @param {{ extension: string, color: string, size?: 'sm'|'md'|'lg' }} props
 */
export default function FileTypeIcon({ extension, color, size = 'md' }) {
  const sizes = {
    sm: { outer: 'w-10 h-12', badge: 'text-[8px] bottom-0.5 px-0.5', fold: 'border-r-[10px] border-b-[10px]' },
    md: { outer: 'w-12 h-14', badge: 'text-[9px] bottom-1   px-1',   fold: 'border-r-[12px] border-b-[12px]' },
    lg: { outer: 'w-16 h-20', badge: 'text-[11px] bottom-1  px-1.5', fold: 'border-r-[16px] border-b-[16px]' },
  }[size];

  /** Tailwind bg colour derived from the artifact's color token. */
  const bgMap = {
    blue:   'bg-blue-100   text-blue-700   border-blue-200',
    purple: 'bg-purple-100 text-purple-700 border-purple-200',
    green:  'bg-green-100  text-green-700  border-green-200',
    amber:  'bg-amber-100  text-amber-700  border-amber-200',
    rose:   'bg-rose-100   text-rose-700   border-rose-200',
  };

  const colorClasses = bgMap[color] || bgMap.blue;
  const [bg, text] = colorClasses.split(' ');

  return (
    <div className={`relative ${sizes.outer} flex-shrink-0`}>
      {/* File body */}
      <div className={`absolute inset-0 rounded-sm ${bg} border ${colorClasses.split(' ')[2]}`} />

      {/* Folded top-right corner */}
      <div
        className={`absolute top-0 right-0 w-0 h-0
                    border-l-transparent border-b-transparent
                    border-l-[12px] ${sizes.fold}
                    border-white/70`}
      />

      {/* Extension badge at the bottom */}
      <span
        className={`absolute left-0 right-0 text-center font-bold uppercase
                    tracking-wider ${text} ${sizes.badge}`}
      >
        .{extension}
      </span>
    </div>
  );
}