import { useState } from 'react';
import type { SampleJD } from '../types';

interface Props {
  jdText: string;
  onChange: (text: string) => void;
  onAnalyze: () => void;
  sampleJDs: SampleJD[];
  loading: boolean;
}

export default function JDInputPanel({ jdText, onChange, onAnalyze, sampleJDs, loading }: Props) {
  const [selectedSample, setSelectedSample] = useState('');

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-1)] p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-[var(--text-primary)]">Job Description</h2>
        <select
          className="text-xs bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-secondary)] max-w-[220px]"
          value={selectedSample}
          onChange={(e) => {
            const id = e.target.value;
            setSelectedSample(id);
            const sample = sampleJDs.find((s) => s.id === id);
            if (sample) onChange(sample.text);
          }}
        >
          <option value="">Load sample JD…</option>
          {sampleJDs.map((s) => (
            <option key={s.id} value={s.id}>
              {s.label}
            </option>
          ))}
        </select>
      </div>

      <textarea
        className="w-full h-56 resize-y rounded-lg bg-[var(--surface-2)] border border-[var(--border)] p-3 text-sm leading-relaxed text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--accent)]"
        placeholder="Paste the full job description here — required skills, experience, education, location…"
        value={jdText}
        onChange={(e) => onChange(e.target.value)}
      />

      <button
        onClick={onAnalyze}
        disabled={loading || jdText.trim().length < 20}
        className="self-start rounded-lg bg-[var(--accent)] disabled:opacity-40 disabled:cursor-not-allowed px-4 py-2 text-sm font-medium text-white hover:brightness-110 transition"
      >
        {loading ? 'Analyzing…' : 'Analyze JD'}
      </button>
    </div>
  );
}
