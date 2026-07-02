interface Props {
  locations: string[];
  locationFilter: string;
  onLocationChange: (v: string) => void;
  minExperienceFilter: number | '';
  onMinExperienceChange: (v: number | '') => void;
  topN: number;
  onTopNChange: (v: number) => void;
}

export default function FiltersBar({
  locations,
  locationFilter,
  onLocationChange,
  minExperienceFilter,
  onMinExperienceChange,
  topN,
  onTopNChange,
}: Props) {
  return (
    <div className="flex flex-wrap items-center gap-3 text-sm">
      <div className="flex items-center gap-1.5">
        <label className="text-xs text-[var(--text-muted)]">Location</label>
        <select
          className="bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
          value={locationFilter}
          onChange={(e) => onLocationChange(e.target.value)}
        >
          <option value="">Any</option>
          {locations.map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
      </div>

      <div className="flex items-center gap-1.5">
        <label className="text-xs text-[var(--text-muted)]">Min exp. (yrs)</label>
        <input
          type="number"
          min={0}
          className="w-20 bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
          value={minExperienceFilter}
          onChange={(e) => onMinExperienceChange(e.target.value === '' ? '' : Number(e.target.value))}
        />
      </div>

      <div className="flex items-center gap-1.5">
        <label className="text-xs text-[var(--text-muted)]">Show top</label>
        <select
          className="bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
          value={topN}
          onChange={(e) => onTopNChange(Number(e.target.value))}
        >
          {[10, 25, 50, 100].map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
