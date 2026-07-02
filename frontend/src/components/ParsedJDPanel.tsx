import { useState } from 'react';
import { X, Plus, Sparkles } from 'lucide-react';
import type { ParsedJD } from '../types';

interface Props {
  parsedJD: ParsedJD;
  onUpdate: (jd: ParsedJD) => void;
}

const EDUCATION_LEVELS = ['Diploma', "Bachelor's", "Master's", 'PhD'];

function SkillChip({
  skill,
  variant,
  onClick,
  onRemove,
}: {
  skill: string;
  variant: 'required' | 'nice';
  onClick: () => void;
  onRemove: () => void;
}) {
  const base =
    variant === 'required'
      ? 'bg-[var(--metric-skill)]/15 border-[var(--metric-skill)]/40 text-[#8fbdf2]'
      : 'bg-white/5 border-[var(--border)] text-[var(--text-secondary)]';
  return (
    <span
      className={`group inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs cursor-pointer ${base}`}
      onClick={onClick}
      title={variant === 'required' ? 'Click to move to nice-to-have' : 'Click to mark as required'}
    >
      {skill}
      <X
        size={12}
        className="opacity-0 group-hover:opacity-70 hover:!opacity-100"
        onClick={(e) => {
          e.stopPropagation();
          onRemove();
        }}
      />
    </span>
  );
}

export default function ParsedJDPanel({ parsedJD, onUpdate }: Props) {
  const [newSkill, setNewSkill] = useState('');

  const toggleSkill = (skill: string, from: 'required' | 'nice') => {
    if (from === 'required') {
      onUpdate({
        ...parsedJD,
        required_skills: parsedJD.required_skills.filter((s) => s !== skill),
        nice_to_have_skills: [...parsedJD.nice_to_have_skills, skill],
      });
    } else {
      onUpdate({
        ...parsedJD,
        nice_to_have_skills: parsedJD.nice_to_have_skills.filter((s) => s !== skill),
        required_skills: [...parsedJD.required_skills, skill],
      });
    }
  };

  const removeSkill = (skill: string, from: 'required' | 'nice') => {
    if (from === 'required') {
      onUpdate({ ...parsedJD, required_skills: parsedJD.required_skills.filter((s) => s !== skill) });
    } else {
      onUpdate({ ...parsedJD, nice_to_have_skills: parsedJD.nice_to_have_skills.filter((s) => s !== skill) });
    }
  };

  const addSkill = () => {
    const skill = newSkill.trim();
    if (!skill) return;
    if (
      parsedJD.required_skills.includes(skill) ||
      parsedJD.nice_to_have_skills.includes(skill)
    ) {
      setNewSkill('');
      return;
    }
    onUpdate({ ...parsedJD, required_skills: [...parsedJD.required_skills, skill] });
    setNewSkill('');
  };

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-1)] p-5 flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <Sparkles size={16} className="text-[var(--accent)]" />
        <h2 className="text-base font-semibold text-[var(--text-primary)]">Extracted Requirements</h2>
        <span className="text-xs text-[var(--text-muted)]">— editable, review before ranking</span>
      </div>

      <div className="grid grid-cols-2 gap-4 text-sm">
        <div>
          <label className="text-xs text-[var(--text-muted)] block mb-1">Title</label>
          <input
            className="w-full bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
            value={parsedJD.title || ''}
            onChange={(e) => onUpdate({ ...parsedJD, title: e.target.value })}
          />
        </div>
        <div>
          <label className="text-xs text-[var(--text-muted)] block mb-1">Location</label>
          <input
            className="w-full bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
            placeholder="Any"
            value={parsedJD.location || ''}
            onChange={(e) => onUpdate({ ...parsedJD, location: e.target.value || null })}
          />
        </div>
        <div>
          <label className="text-xs text-[var(--text-muted)] block mb-1">Min experience (years)</label>
          <input
            type="number"
            min={0}
            step={0.5}
            className="w-full bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
            placeholder="Not specified"
            value={parsedJD.min_experience_years ?? ''}
            onChange={(e) =>
              onUpdate({
                ...parsedJD,
                min_experience_years: e.target.value === '' ? null : Number(e.target.value),
              })
            }
          />
        </div>
        <div>
          <label className="text-xs text-[var(--text-muted)] block mb-1">Min education level</label>
          <select
            className="w-full bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-[var(--text-primary)]"
            value={parsedJD.min_education_level || ''}
            onChange={(e) => onUpdate({ ...parsedJD, min_education_level: e.target.value || null })}
          >
            <option value="">Not specified</option>
            {EDUCATION_LEVELS.map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between mb-1.5">
          <label className="text-xs text-[var(--text-muted)]">
            Required skills ({parsedJD.required_skills.length})
          </label>
        </div>
        <div className="flex flex-wrap gap-1.5 min-h-[28px]">
          {parsedJD.required_skills.length === 0 && (
            <span className="text-xs text-[var(--text-muted)] italic">None extracted — add manually below</span>
          )}
          {parsedJD.required_skills.map((s) => (
            <SkillChip
              key={s}
              skill={s}
              variant="required"
              onClick={() => toggleSkill(s, 'required')}
              onRemove={() => removeSkill(s, 'required')}
            />
          ))}
        </div>
      </div>

      <div>
        <label className="text-xs text-[var(--text-muted)] block mb-1.5">
          Nice-to-have skills ({parsedJD.nice_to_have_skills.length})
        </label>
        <div className="flex flex-wrap gap-1.5 min-h-[28px]">
          {parsedJD.nice_to_have_skills.map((s) => (
            <SkillChip
              key={s}
              skill={s}
              variant="nice"
              onClick={() => toggleSkill(s, 'nice')}
              onRemove={() => removeSkill(s, 'nice')}
            />
          ))}
        </div>
      </div>

      <div className="flex items-center gap-2">
        <input
          className="flex-1 bg-[var(--surface-2)] border border-[var(--border)] rounded-md px-2 py-1.5 text-sm text-[var(--text-primary)]"
          placeholder="Add a skill not picked up automatically…"
          value={newSkill}
          onChange={(e) => setNewSkill(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addSkill()}
        />
        <button
          onClick={addSkill}
          className="rounded-md bg-white/10 hover:bg-white/15 px-2.5 py-1.5 text-[var(--text-secondary)]"
        >
          <Plus size={14} />
        </button>
      </div>
    </div>
  );
}
