import { useState } from 'react';
import { ChevronDown, MapPin, Mail, Phone, Briefcase, GraduationCap, AlertTriangle, Info } from 'lucide-react';
import type { RankedCandidate } from '../types';
import ScoreBar from './ScoreBar';
import FinalScoreBadge from './FinalScoreBadge';

interface Props {
  rank: number;
  candidate: RankedCandidate;
}

const FLAG_STYLES: Record<string, { color: string; icon: typeof AlertTriangle }> = {
  critical: { color: 'var(--status-critical)', icon: AlertTriangle },
  warning: { color: 'var(--status-warning)', icon: AlertTriangle },
  info: { color: 'var(--text-muted)', icon: Info },
};

export default function CandidateCard({ rank, candidate }: Props) {
  const [open, setOpen] = useState(false);
  const s = candidate.score;

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-1)] overflow-hidden">
      <button
        className="w-full flex items-center gap-4 p-4 text-left hover:bg-white/[0.03] transition"
        onClick={() => setOpen(!open)}
      >
        <span className="w-6 shrink-0 text-center text-sm text-[var(--text-muted)] tabular-nums">{rank}</span>
        <FinalScoreBadge value={s.final_score} />

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-medium text-[var(--text-primary)]">{candidate.full_name}</span>
            {candidate.quality_flags.length > 0 && (
              <span className="flex items-center gap-1">
                {candidate.quality_flags.map((f, i) => {
                  const style = FLAG_STYLES[f.severity] ?? FLAG_STYLES.info;
                  const Icon = style.icon;
                  return <Icon key={i} size={14} style={{ color: style.color }} />;
                })}
              </span>
            )}
          </div>
          <div className="text-sm text-[var(--text-secondary)] truncate">{candidate.current_title}</div>
          <div className="flex items-center gap-3 mt-1 text-xs text-[var(--text-muted)] flex-wrap">
            <span className="flex items-center gap-1">
              <MapPin size={12} /> {candidate.location}
            </span>
            <span className="flex items-center gap-1">
              <Briefcase size={12} /> {candidate.total_experience_years ?? '—'} yrs
            </span>
            <span className="flex items-center gap-1">
              <GraduationCap size={12} /> {candidate.education_level ?? 'Unknown'}
            </span>
          </div>
        </div>

        <div className="hidden md:flex flex-col gap-1 w-48 shrink-0">
          <div className="text-xs text-[var(--text-muted)]">
            {candidate.skill_detail.matched_required.length} required skill{candidate.skill_detail.matched_required.length === 1 ? '' : 's'} matched
          </div>
          <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
            <div
              className="h-full rounded-full"
              style={{
                width: `${s.skill_match * 100}%`,
                background: 'var(--metric-skill)',
              }}
            />
          </div>
        </div>

        <ChevronDown
          size={18}
          className={`shrink-0 text-[var(--text-muted)] transition-transform ${open ? 'rotate-180' : ''}`}
        />
      </button>

      {open && (
        <div className="border-t border-[var(--border)] p-4 flex flex-col gap-4 bg-[var(--surface-2)]/40">
          <div className="grid md:grid-cols-2 gap-6">
            <div className="flex flex-col gap-2">
              <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)]">Score breakdown</h4>
              <ScoreBar label="Skill match" value={s.skill_match} color="var(--metric-skill)" />
              <ScoreBar label="Experience fit" value={s.experience_fit} color="var(--metric-experience)" />
              <ScoreBar label="Education fit" value={s.education_fit} color="var(--metric-education)" />
              <ScoreBar label="Résumé relevance" value={s.semantic_relevance} color="var(--metric-semantic)" />
              <ScoreBar label="Data quality" value={s.data_quality} color="var(--metric-quality)" />
            </div>

            <div className="flex flex-col gap-3">
              <div>
                <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)] mb-1.5">Contact</h4>
                <div className="text-sm text-[var(--text-secondary)] flex flex-col gap-1">
                  <span className="flex items-center gap-1.5">
                    <Mail size={13} /> {candidate.email}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Phone size={13} /> {candidate.phone}
                  </span>
                </div>
              </div>
              <div>
                <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)] mb-1.5">Companies</h4>
                <p className="text-sm text-[var(--text-secondary)]">{candidate.past_companies}</p>
              </div>
              <div className="flex gap-4 text-sm text-[var(--text-secondary)]">
                <span>CTC exp.: {candidate.expected_ctc_lakhs ?? '—'} LPA</span>
                <span>Notice: {candidate.notice_period_days ?? '—'} days</span>
              </div>
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                Matched required skills
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {candidate.skill_detail.matched_required.length === 0 && (
                  <span className="text-xs text-[var(--text-muted)] italic">None</span>
                )}
                {candidate.skill_detail.matched_required.map((sk) => (
                  <span
                    key={sk}
                    className="text-xs rounded-full px-2 py-0.5 bg-[var(--status-good)]/15 text-[#6fd66f] border border-[var(--status-good)]/30"
                  >
                    {sk}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                Missing required skills
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {candidate.skill_detail.missing_required.length === 0 && (
                  <span className="text-xs text-[var(--text-muted)] italic">None — all matched</span>
                )}
                {candidate.skill_detail.missing_required.map((sk) => (
                  <span
                    key={sk}
                    className="text-xs rounded-full px-2 py-0.5 bg-[var(--status-critical)]/15 text-[#f0928f] border border-[var(--status-critical)]/30"
                  >
                    {sk}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div>
            <h4 className="text-xs uppercase tracking-wide text-[var(--text-muted)] mb-1.5">Why this rank</h4>
            <ul className="text-sm text-[var(--text-secondary)] flex flex-col gap-1 list-disc list-inside">
              {candidate.explanation.map((line, i) => (
                <li key={i}>{line}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
