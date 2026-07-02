interface Props {
  label: string;
  value: number; // 0..1
  color: string;
}

export default function ScoreBar({ label, value, color }: Props) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return (
    <div className="flex items-center gap-3 text-sm">
      <span className="w-36 shrink-0 text-[var(--text-secondary)]">{label}</span>
      <div className="h-2 flex-1 rounded-full bg-white/10 overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <span className="w-10 shrink-0 text-right font-medium tabular-nums text-[var(--text-primary)]">
        {pct}%
      </span>
    </div>
  );
}
