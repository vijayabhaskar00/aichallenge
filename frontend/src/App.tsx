import { useEffect, useMemo, useState } from 'react';
import { Users, Download, Loader2, SearchX } from 'lucide-react';
import type { MetaResponse, ParsedJD, RankedCandidate, RankWeights, SampleJD } from './types';
import { DEFAULT_WEIGHTS } from './types';
import { exportRanked, fetchMeta, fetchSampleJDs, parseJD, rankCandidates } from './api';
import JDInputPanel from './components/JDInputPanel';
import ParsedJDPanel from './components/ParsedJDPanel';
import WeightsPanel from './components/WeightsPanel';
import FiltersBar from './components/FiltersBar';
import CandidateCard from './components/CandidateCard';

export default function App() {
  const [jdText, setJdText] = useState('');
  const [parsedJD, setParsedJD] = useState<ParsedJD | null>(null);
  const [sampleJDs, setSampleJDs] = useState<SampleJD[]>([]);
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [weights, setWeights] = useState<RankWeights>(DEFAULT_WEIGHTS);

  const [locationFilter, setLocationFilter] = useState('');
  const [minExperienceFilter, setMinExperienceFilter] = useState<number | ''>('');
  const [topN, setTopN] = useState(25);

  const [results, setResults] = useState<RankedCandidate[]>([]);
  const [totalConsidered, setTotalConsidered] = useState(0);

  const [analyzing, setAnalyzing] = useState(false);
  const [ranking, setRanking] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  useEffect(() => {
    fetchSampleJDs().then(setSampleJDs).catch(() => {});
    fetchMeta().then(setMeta).catch(() => {});
  }, []);

  const rankParams = useMemo(
    () =>
      parsedJD
        ? {
            parsed_jd: parsedJD,
            weights,
            top_n: topN,
            location_filter: locationFilter || null,
            min_experience_filter: minExperienceFilter === '' ? null : minExperienceFilter,
          }
        : null,
    [parsedJD, weights, topN, locationFilter, minExperienceFilter]
  );

  const handleAnalyze = async () => {
    setError(null);
    setAnalyzing(true);
    try {
      const jd = await parseJD(jdText);
      setParsedJD(jd);
      setResults([]);
      setHasSearched(false);
    } catch {
      setError('Could not analyze the job description. Please check the text and try again.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRank = async () => {
    if (!rankParams) return;
    setError(null);
    setRanking(true);
    try {
      const res = await rankCandidates(rankParams);
      setResults(res.results);
      setTotalConsidered(res.total_candidates_considered);
      setHasSearched(true);
    } catch {
      setError('Ranking failed. Please try again.');
    } finally {
      setRanking(false);
    }
  };

  const handleExport = async () => {
    if (!rankParams) return;
    setExporting(true);
    setError(null);
    try {
      await exportRanked(rankParams);
    } catch {
      setError('Export failed. Please try again.');
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="min-h-full flex flex-col">
      <header className="border-b border-[var(--border)] bg-[var(--surface-1)]/60 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-[var(--accent)]/15 border border-[var(--accent)]/40 flex items-center justify-center">
            <Users size={18} className="text-[var(--accent)]" />
          </div>
          <div>
            <h1 className="text-lg font-semibold leading-tight">Intelligent Candidate Discovery</h1>
            <p className="text-xs text-[var(--text-muted)]">
              JD-grounded ranking · explainable scoring · {meta ? `${meta.total_candidates} candidates indexed` : '…'}
            </p>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto w-full px-6 py-6 flex flex-col gap-6 flex-1">
        <div className="grid lg:grid-cols-2 gap-6">
          <JDInputPanel
            jdText={jdText}
            onChange={setJdText}
            onAnalyze={handleAnalyze}
            sampleJDs={sampleJDs}
            loading={analyzing}
          />
          {parsedJD ? (
            <ParsedJDPanel parsedJD={parsedJD} onUpdate={setParsedJD} />
          ) : (
            <div className="rounded-xl border border-dashed border-[var(--border)] flex items-center justify-center text-sm text-[var(--text-muted)] p-8 text-center">
              Paste or load a job description, then click "Analyze JD" to extract
              required skills, experience and education requirements.
            </div>
          )}
        </div>

        {parsedJD && (
          <>
            <WeightsPanel weights={weights} onChange={setWeights} />

            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface-1)] p-4">
              <FiltersBar
                locations={meta?.locations ?? []}
                locationFilter={locationFilter}
                onLocationChange={setLocationFilter}
                minExperienceFilter={minExperienceFilter}
                onMinExperienceChange={setMinExperienceFilter}
                topN={topN}
                onTopNChange={setTopN}
              />
              <div className="flex items-center gap-2">
                <button
                  onClick={handleRank}
                  disabled={ranking}
                  className="rounded-lg bg-[var(--accent)] disabled:opacity-40 px-4 py-2 text-sm font-medium text-white hover:brightness-110 transition flex items-center gap-2"
                >
                  {ranking && <Loader2 size={14} className="animate-spin" />}
                  Find Candidates
                </button>
                <button
                  onClick={handleExport}
                  disabled={exporting || results.length === 0}
                  className="rounded-lg border border-[var(--border)] disabled:opacity-40 px-4 py-2 text-sm font-medium text-[var(--text-primary)] hover:bg-white/5 transition flex items-center gap-2"
                >
                  {exporting ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
                  Export to Excel
                </button>
              </div>
            </div>
          </>
        )}

        {error && (
          <div className="rounded-lg border border-[var(--status-critical)]/40 bg-[var(--status-critical)]/10 text-[#f0928f] text-sm px-4 py-2.5">
            {error}
          </div>
        )}

        {hasSearched && (
          <div className="flex items-center justify-between text-sm text-[var(--text-muted)]">
            <span>
              Showing {results.length} of {totalConsidered} candidates considered
            </span>
          </div>
        )}

        <div className="flex flex-col gap-3">
          {hasSearched && results.length === 0 && (
            <div className="flex flex-col items-center gap-2 py-16 text-[var(--text-muted)]">
              <SearchX size={28} />
              <p className="text-sm">No candidates matched these filters. Try widening location or experience filters.</p>
            </div>
          )}
          {results.map((c, i) => (
            <CandidateCard key={c.candidate_id} rank={i + 1} candidate={c} />
          ))}
        </div>
      </main>

      <footer className="border-t border-[var(--border)] py-4 text-center text-xs text-[var(--text-muted)]">
        Built for the Redrob Intelligent Candidate Discovery challenge — scoring and explanations are rule-based and fully auditable.
      </footer>
    </div>
  );
}
