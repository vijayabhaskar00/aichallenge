// Client-side port of backend/app/ranking.py — same five-signal scoring and
// grounded, template-built explanations. Runs entirely in the browser
// against the bundled candidates.csv, no backend required.
import type {
  ParsedJD, QualityFlag, RankedCandidate, RankWeights, ScoreBreakdown, SkillMatchDetail,
} from '../types';
import type { Candidate } from './csvStore';
import { EDUCATION_RANK } from './skillsTaxonomy';
import { fuzzyMatch } from './fuzzyMatch';
import { buildTfidfIndex, cosineSimilarity, vectorizeQuery, type TfidfIndex } from './tfidf';

const SKILL_STUFFING_THRESHOLD = 20;
const MIN_PLAUSIBLE_WORK_AGE = 16;

function normalize(skill: string): string {
  return skill.trim().toLowerCase();
}

function matchSkills(candidateSkills: string[], required: string[], niceToHave: string[]): SkillMatchDetail {
  const normalizedCandidate = new Map(candidateSkills.map((s) => [normalize(s), s]));
  const normalizedKeys = [...normalizedCandidate.keys()];

  function matchList(jdSkills: string[]): [string[], string[]] {
    const matched: string[] = [];
    const missing: string[] = [];
    for (const skill of jdSkills) {
      const norm = normalize(skill);
      if (normalizedCandidate.has(norm)) {
        matched.push(skill);
        continue;
      }
      const fuzzy = fuzzyMatch(norm, normalizedKeys);
      if (fuzzy) matched.push(skill);
      else missing.push(skill);
    }
    return [matched, missing];
  }

  const [matchedRequired, missingRequired] = matchList(required);
  const [matchedNice] = matchList(niceToHave);

  const allJdNormalized = new Set([...required, ...niceToHave].map(normalize));
  const extra = candidateSkills.filter((s) => !allJdNormalized.has(normalize(s)));

  return {
    matched_required: matchedRequired,
    missing_required: missingRequired,
    matched_nice_to_have: matchedNice,
    extra_skills: extra,
  };
}

function scoreSkillMatch(detail: SkillMatchDetail, required: string[], niceToHave: string[]): number {
  if (required.length === 0 && niceToHave.length === 0) return 0.5;
  const requiredRatio = required.length ? detail.matched_required.length / required.length : 1.0;
  const niceRatio = niceToHave.length ? detail.matched_nice_to_have.length / niceToHave.length : 0.0;
  return Math.round(Math.min(1.0, 0.8 * requiredRatio + 0.2 * niceRatio) * 10000) / 10000;
}

function scoreExperienceFit(candidateYears: number | null, minExp: number | null, maxExp: number | null): number {
  if (minExp === null) return 1.0;
  if (candidateYears === null) return 0.3;
  if (candidateYears >= minExp) {
    if (maxExp && candidateYears > maxExp * 1.5) {
      const overshoot = candidateYears - maxExp;
      return Math.round(Math.max(0.6, 1 - overshoot * 0.03) * 10000) / 10000;
    }
    return 1.0;
  }
  const deficit = minExp - candidateYears;
  return Math.round(Math.max(0.0, 1 - deficit / minExp) * 10000) / 10000;
}

function scoreEducationFit(candidateLevel: string | null, minLevel: string | null): number {
  if (minLevel === null) return 1.0;
  if (!candidateLevel || !(candidateLevel in EDUCATION_RANK)) return 0.3;
  const candidateRank = EDUCATION_RANK[candidateLevel];
  const requiredRank = EDUCATION_RANK[minLevel];
  if (candidateRank >= requiredRank) return 1.0;
  const gap = requiredRank - candidateRank;
  return Math.round(Math.max(0.0, 1 - gap * 0.4) * 10000) / 10000;
}

function detectQualityFlags(c: Candidate): QualityFlag[] {
  const flags: QualityFlag[] = [];

  if (c.skills_list.length === 0) {
    flags.push({ code: 'missing_skills', severity: 'critical', message: 'Profile has no listed skills.' });
  }
  if (c.total_experience_years === null) {
    flags.push({ code: 'missing_experience', severity: 'warning', message: 'Total experience is missing from the profile.' });
  }
  if (c.skills_list.length > SKILL_STUFFING_THRESHOLD) {
    flags.push({
      code: 'skill_stuffing', severity: 'warning',
      message: `Lists ${c.skills_list.length} skills — unusually high, possible keyword stuffing.`,
    });
  }
  if (c.age !== null && c.total_experience_years !== null && c.age - c.total_experience_years < MIN_PLAUSIBLE_WORK_AGE) {
    flags.push({ code: 'experience_age_inconsistency', severity: 'warning', message: 'Stated experience is implausible relative to age.' });
  }
  if (c.is_duplicate_profile) {
    flags.push({
      code: 'duplicate_profile', severity: 'warning',
      message: 'Résumé text is near-identical to another profile in the pool — possible duplicate or templated submission.',
    });
  }
  return flags;
}

function scoreDataQuality(flags: QualityFlag[]): number {
  const penalty: Record<string, number> = { critical: 0.4, warning: 0.3, info: 0.1 };
  let score = 1.0;
  for (const f of flags) score -= penalty[f.severity] ?? 0.1;
  return Math.round(Math.max(0.0, score) * 10000) / 10000;
}

function buildExplanation(
  c: Candidate, detail: SkillMatchDetail, required: string[], niceToHave: string[],
  expScore: number, minExp: number | null, eduScore: number, minLevel: string | null,
  semantic: number, flags: QualityFlag[]
): string[] {
  const lines: string[] = [];

  if (required.length) {
    lines.push(
      `Matches ${detail.matched_required.length}/${required.length} required skills` +
      (detail.matched_required.length ? `: ${detail.matched_required.join(', ')}.` : '.')
    );
    if (detail.missing_required.length) {
      lines.push(`Missing required skills: ${detail.missing_required.join(', ')}.`);
    }
  }
  if (niceToHave.length) {
    lines.push(`Matches ${detail.matched_nice_to_have.length}/${niceToHave.length} nice-to-have skills.`);
  }

  if (minExp !== null) {
    if (c.total_experience_years === null) {
      lines.push('Experience requirement could not be verified — value missing from profile.');
    } else {
      lines.push(`Has ${c.total_experience_years} years of experience vs. ${minExp}+ years required (fit score ${Math.round(expScore * 100)}%).`);
    }
  } else {
    lines.push('JD did not specify a minimum experience requirement.');
  }

  if (minLevel !== null) {
    lines.push(
      `Education: ${c.education_level || 'unspecified'} in ${c.education_field || 'unspecified field'} ` +
      `vs. minimum requirement of ${minLevel} (fit score ${Math.round(eduScore * 100)}%).`
    );
  }

  lines.push(`Résumé text relevance to JD (TF-IDF cosine similarity): ${Math.round(semantic * 100)}%.`);

  for (const f of flags) {
    lines.push(`Data quality flag (${f.severity}): ${f.message}`);
  }

  return lines;
}

export interface RankParams {
  parsedJD: ParsedJD;
  weights?: RankWeights;
  topN?: number;
  locationFilter?: string | null;
  minExperienceFilter?: number | null;
}

export interface RankResult {
  results: RankedCandidate[];
  totalConsidered: number;
}

let cachedIndex: { candidates: Candidate[]; index: TfidfIndex } | null = null;

function getTfidfIndex(candidates: Candidate[]): TfidfIndex {
  if (cachedIndex && cachedIndex.candidates === candidates) return cachedIndex.index;
  const index = buildTfidfIndex(candidates.map((c) => c.corpus_text));
  cachedIndex = { candidates, index };
  return index;
}

export function rankCandidates(allCandidates: Candidate[], params: RankParams): RankResult {
  const { parsedJD: jd, topN = 25, locationFilter, minExperienceFilter } = params;
  let weights: RankWeights = params.weights || {
    skill_match: 0.45, experience_fit: 0.20, education_fit: 0.10, semantic_relevance: 0.15, data_quality: 0.10,
  };
  const weightSum = weights.skill_match + weights.experience_fit + weights.education_fit + weights.semantic_relevance + weights.data_quality;
  if (weightSum <= 0) {
    weights = { skill_match: 0.45, experience_fit: 0.20, education_fit: 0.10, semantic_relevance: 0.15, data_quality: 0.10 };
  } else if (Math.abs(weightSum - 1.0) > 1e-6) {
    weights = {
      skill_match: weights.skill_match / weightSum,
      experience_fit: weights.experience_fit / weightSum,
      education_fit: weights.education_fit / weightSum,
      semantic_relevance: weights.semantic_relevance / weightSum,
      data_quality: weights.data_quality / weightSum,
    };
  }

  let pool = allCandidates;
  if (locationFilter) {
    pool = pool.filter((c) => c.location.toLowerCase() === locationFilter.toLowerCase());
  }
  if (minExperienceFilter !== null && minExperienceFilter !== undefined) {
    pool = pool.filter((c) => (c.total_experience_years ?? 0) >= minExperienceFilter);
  }
  const totalConsidered = pool.length;
  if (totalConsidered === 0) return { results: [], totalConsidered: 0 };

  const tfidfIndex = getTfidfIndex(allCandidates);
  const jdVector = vectorizeQuery(tfidfIndex, jd.raw_text);
  const poolIndexById = new Map(allCandidates.map((c, i) => [c.candidate_id, i]));

  const scored = pool.map((c) => {
    const detail = matchSkills(c.skills_list, jd.required_skills, jd.nice_to_have_skills);
    const skillScore = scoreSkillMatch(detail, jd.required_skills, jd.nice_to_have_skills);
    const expScore = scoreExperienceFit(c.total_experience_years, jd.min_experience_years, jd.max_experience_years);
    const eduScore = scoreEducationFit(c.education_level || null, jd.min_education_level);
    const docIdx = poolIndexById.get(c.candidate_id)!;
    const semantic = Math.max(0, Math.min(1, cosineSimilarity(jdVector, tfidfIndex.docVectors[docIdx])));
    const flags = detectQualityFlags(c);
    const qualityScore = scoreDataQuality(flags);

    const final = Math.round(
      (weights.skill_match * skillScore +
        weights.experience_fit * expScore +
        weights.education_fit * eduScore +
        weights.semantic_relevance * semantic +
        weights.data_quality * qualityScore) * 10000
    ) / 10000;

    const score: ScoreBreakdown = {
      skill_match: skillScore, experience_fit: expScore, education_fit: eduScore,
      semantic_relevance: Math.round(semantic * 10000) / 10000, data_quality: qualityScore, final_score: final,
    };
    const explanation = buildExplanation(c, detail, jd.required_skills, jd.nice_to_have_skills, expScore, jd.min_experience_years, eduScore, jd.min_education_level, semantic, flags);

    return { c, score, detail, flags, explanation };
  });

  scored.sort((a, b) => b.score.final_score - a.score.final_score);
  const top = scored.slice(0, topN);

  const results: RankedCandidate[] = top.map(({ c, score, detail, flags, explanation }) => ({
    candidate_id: c.candidate_id,
    full_name: c.full_name,
    email: c.email,
    phone: c.phone,
    location: c.location,
    current_title: c.current_title,
    total_experience_years: c.total_experience_years,
    education_level: c.education_level || null,
    education_field: c.education_field || null,
    skills: c.skills_list,
    past_companies: c.past_companies,
    summary: c.summary,
    expected_ctc_lakhs: c.expected_ctc_lakhs,
    notice_period_days: c.notice_period_days,
    score,
    skill_detail: detail,
    quality_flags: flags,
    explanation,
  }));

  return { results, totalConsidered };
}
