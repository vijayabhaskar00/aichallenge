export interface ParsedJD {
  title: string | null;
  inferred_domain: string | null;
  seniority: string | null;
  required_skills: string[];
  nice_to_have_skills: string[];
  min_experience_years: number | null;
  max_experience_years: number | null;
  min_education_level: string | null;
  location: string | null;
  raw_text: string;
}

export interface RankWeights {
  skill_match: number;
  experience_fit: number;
  education_fit: number;
  semantic_relevance: number;
  data_quality: number;
}

export interface SkillMatchDetail {
  matched_required: string[];
  missing_required: string[];
  matched_nice_to_have: string[];
  extra_skills: string[];
}

export interface ScoreBreakdown {
  skill_match: number;
  experience_fit: number;
  education_fit: number;
  semantic_relevance: number;
  data_quality: number;
  final_score: number;
}

export interface QualityFlag {
  code: string;
  message: string;
  severity: 'info' | 'warning' | 'critical';
}

export interface RankedCandidate {
  candidate_id: string;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  current_title: string;
  total_experience_years: number | null;
  education_level: string | null;
  education_field: string | null;
  skills: string[];
  past_companies: string;
  summary: string;
  expected_ctc_lakhs: number | null;
  notice_period_days: number | null;
  score: ScoreBreakdown;
  skill_detail: SkillMatchDetail;
  quality_flags: QualityFlag[];
  explanation: string[];
}

export interface RankResponse {
  parsed_jd: ParsedJD;
  total_candidates_considered: number;
  results: RankedCandidate[];
}

export interface SampleJD {
  id: string;
  label: string;
  text: string;
}

export interface MetaResponse {
  total_candidates: number;
  locations: string[];
  domains: string[];
  education_levels: string[];
}

export const DEFAULT_WEIGHTS: RankWeights = {
  skill_match: 0.45,
  experience_fit: 0.2,
  education_fit: 0.1,
  semantic_relevance: 0.15,
  data_quality: 0.1,
};
