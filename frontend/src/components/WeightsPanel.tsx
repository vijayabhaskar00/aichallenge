import { RotateCcw } from 'lucide-react';
import type { RankWeights } from '../types';
import { DEFAULT_WEIGHTS } from '../types';

interface Props {
  weights: RankWeights;
  onChange: (w: RankWeights) => void;
}

const METRICS: { key: keyof RankWeights; label: string; color: string }[] = [
  { key: 'skill_match', label: 'Skill match', color: 'var(--metric-skill)' },
  { key: 'experience_fit', label: 'Experience fit', color: 'var(--metric-experience)' },
  { key: 'education_fit', label: 'Education fit', color: 'var(--metric-education)' },
  { key: 'semantic_relevance', label: 'Résumé relevance', color: 'var(--metric-semantic)' },
  { key: 'data_quality', label: 'Data quality', color: 'var(--metric-quality)' },
];

export default function WeightsPanel({ weights, onChange }: Props) {
  const total = Object.values(weights).reduce((a, b) => a + b, 0);

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-1)] p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-[var(--text-primary)]">Ranking Weights</h2>
        <button
          className="flex items-center gap-1 text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)]"
          onClick={() => onChange(DEFAULT_WEIGHTS)}
        >
          <RotateCcw size={12} /> Reset
        </button>
      </div>

      <div className="flex flex-col gap-2.5">
        {METRICS.map(({ key, label, color }) => (
          <div key={key} className="flex items-center gap-3 text-sm">
            <span className="w-32 shrink-0 text-[var(--text-secondary)]">{label}</span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={weights[key]}
              onChange={(e) => onChange({ ...weights, [key]: Number(e.target.value) })}
              className="flex-1 accent-[var(--accent)]"
              style={{ accentColor: color }}
            />
            <span className="w-10 text-right tabular-nums text-[var(--text-primary)]">
              {Math.round(weights[key] * 100)}%
            </span>
          </div>
        ))}
      </div>

      <p className={`text-xs ${Math.abs(total - 1) > 0.01 ? 'text-[var(--status-warning)]' : 'text-[var(--text-muted)]'}`}>
        Weights sum to {Math.round(total * 100)}% {Math.abs(total - 1) > 0.01 && '(will be normalized automatically)'}
      </p>
    </div>
  );
}
