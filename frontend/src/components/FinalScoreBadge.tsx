interface Props {
  value: number; // 0..1
  size?: 'sm' | 'lg';
}

function bandFor(value: number) {
  if (value >= 0.75) return { color: 'var(--status-good)', label: 'Strong fit' };
  if (value >= 0.5) return { color: 'var(--status-warning)', label: 'Moderate fit' };
  return { color: 'var(--status-critical)', label: 'Weak fit' };
}

export default function FinalScoreBadge({ value, size = 'sm' }: Props) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  const { color, label } = bandFor(value);
  const dims = size === 'lg' ? 'w-16 h-16 text-xl' : 'w-12 h-12 text-sm';

  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={`${dims} rounded-full flex items-center justify-center font-semibold tabular-nums`}
        style={{
          color,
          background: `color-mix(in srgb, ${color} 16%, transparent)`,
          border: `1.5px solid color-mix(in srgb, ${color} 55%, transparent)`,
        }}
        title={label}
      >
        {pct}
      </div>
      <span className="text-[10px] uppercase tracking-wide" style={{ color }}>
        {label}
      </span>
    </div>
  );
}
