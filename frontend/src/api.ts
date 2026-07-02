// Fully client-side data layer — no backend. Everything here runs in the
// browser against the bundled candidates.csv, so the whole app works as a
// static site (e.g. GitHub Pages) with zero server component.
import type { MetaResponse, ParsedJD, RankResponse, RankWeights, SampleJD } from './types';
import { loadCandidates, type Candidate } from './lib/csvStore';
import { parseJD as parseJDLocal } from './lib/jdParser';
import { rankCandidates as rankCandidatesLocal } from './lib/ranking';
import { exportRankedToExcel } from './lib/exportExcel';
import { SAMPLE_JDS } from './lib/sampleJDs';

let candidatesPromise: Promise<Candidate[]> | null = null;

function getCandidates(): Promise<Candidate[]> {
  if (!candidatesPromise) candidatesPromise = loadCandidates();
  return candidatesPromise;
}

export async function fetchSampleJDs(): Promise<SampleJD[]> {
  return SAMPLE_JDS;
}

export async function fetchMeta(): Promise<MetaResponse> {
  const candidates = await getCandidates();
  return {
    total_candidates: candidates.length,
    locations: [...new Set(candidates.map((c) => c.location).filter(Boolean))].sort(),
    domains: [...new Set(candidates.map((c) => c.domain).filter(Boolean))].sort(),
    education_levels: [...new Set(candidates.map((c) => c.education_level).filter(Boolean))].sort(),
  };
}

export async function parseJD(jd_text: string): Promise<ParsedJD> {
  return parseJDLocal(jd_text);
}

export interface RankParams {
  parsed_jd: ParsedJD;
  weights?: RankWeights;
  top_n?: number;
  location_filter?: string | null;
  min_experience_filter?: number | null;
}

export async function rankCandidates(params: RankParams): Promise<RankResponse> {
  const candidates = await getCandidates();
  const { results, totalConsidered } = rankCandidatesLocal(candidates, {
    parsedJD: params.parsed_jd,
    weights: params.weights,
    topN: params.top_n,
    locationFilter: params.location_filter,
    minExperienceFilter: params.min_experience_filter,
  });
  return {
    parsed_jd: params.parsed_jd,
    total_candidates_considered: totalConsidered,
    results,
  };
}

export async function exportRanked(params: RankParams): Promise<void> {
  const candidates = await getCandidates();
  const { results, totalConsidered } = rankCandidatesLocal(candidates, {
    parsedJD: params.parsed_jd,
    weights: params.weights,
    topN: params.top_n,
    locationFilter: params.location_filter,
    minExperienceFilter: params.min_experience_filter,
  });
  exportRankedToExcel(params.parsed_jd, results, totalConsidered);
}
