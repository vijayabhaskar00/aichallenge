// Client-side port of backend/app/jd_parser.py — same deterministic
// regex/dictionary approach, no LLM, fully traceable back to the JD text.
import type { ParsedJD } from '../types';
import { ALL_SKILLS, DOMAIN_TITLES, EDUCATION_LEVELS, INDIAN_CITIES, SKILL_DOMAINS } from './skillsTaxonomy';

const SKILLS_BY_LENGTH = [...ALL_SKILLS].sort((a, b) => b.length - a.length);

function escapeRegExp(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

const SKILL_PATTERNS: [string, RegExp][] = SKILLS_BY_LENGTH.map((skill) => [
  skill,
  new RegExp(`(?<![\\w+#.])${escapeRegExp(skill)}(?![\\w])`, 'i'),
]);

const PREFERRED_SECTION_MARKERS = /(nice.to.have|good.to.have|preferred|bonus|plus point|added advantage)/i;

const EXPERIENCE_RANGE_RE = /(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*years/i;
const EXPERIENCE_MIN_RE = /(?:minimum|at least|min\.?)?\s*(\d+(?:\.\d+)?)\s*\+?\s*years/i;

const EDUCATION_KEYWORDS: Record<string, string> = {
  phd: 'PhD', 'ph.d': 'PhD', doctorate: 'PhD',
  "master's": "Master's", masters: "Master's", 'm.tech': "Master's",
  mtech: "Master's", mba: "Master's", 'm.sc': "Master's", 'ms ': "Master's",
  "bachelor's": "Bachelor's", bachelors: "Bachelor's", 'b.tech': "Bachelor's",
  btech: "Bachelor's", 'b.e': "Bachelor's", 'be ': "Bachelor's",
  'b.sc': "Bachelor's", graduate: "Bachelor's", undergraduate: "Bachelor's",
  diploma: 'Diploma',
};

const SENIORITY_KEYWORDS = [
  'Intern', 'Junior', 'Associate', 'Senior', 'Lead', 'Staff', 'Principal',
  'Manager', 'Director', 'Head', 'VP',
];

function extractSkills(text: string): string[] {
  const found: string[] = [];
  for (const [skill, pattern] of SKILL_PATTERNS) {
    if (pattern.test(text)) found.push(skill);
  }
  return found;
}

function splitRequiredVsPreferred(text: string, foundSkills: string[]): [string[], string[]] {
  const prefMatch = PREFERRED_SECTION_MARKERS.exec(text);
  if (!prefMatch) return [foundSkills, []];

  const prefStart = prefMatch.index;
  const required: string[] = [];
  const niceToHave: string[] = [];
  for (const [skill, pattern] of SKILL_PATTERNS) {
    if (!foundSkills.includes(skill)) continue;
    const m = pattern.exec(text);
    if (m && m.index >= prefStart) niceToHave.push(skill);
    else required.push(skill);
  }
  return [required, niceToHave];
}

function extractExperience(text: string): [number | null, number | null] {
  const rangeMatch = EXPERIENCE_RANGE_RE.exec(text);
  if (rangeMatch) return [parseFloat(rangeMatch[1]), parseFloat(rangeMatch[2])];
  const minMatch = EXPERIENCE_MIN_RE.exec(text);
  if (minMatch) return [parseFloat(minMatch[1]), null];
  return [null, null];
}

function extractEducation(text: string): string | null {
  const lowered = text.toLowerCase();
  let bestLevel: string | null = null;
  let bestRank = -1;
  for (const [kw, level] of Object.entries(EDUCATION_KEYWORDS)) {
    if (lowered.includes(kw)) {
      const rank = EDUCATION_LEVELS.indexOf(level);
      if (bestLevel === null || rank < bestRank) {
        bestLevel = level;
        bestRank = rank;
      }
    }
  }
  return bestLevel;
}

function extractLocation(text: string): string | null {
  for (const city of INDIAN_CITIES) {
    if (new RegExp(`\\b${escapeRegExp(city)}\\b`, 'i').test(text)) return city;
  }
  return null;
}

function extractSeniority(text: string): string | null {
  for (const kw of SENIORITY_KEYWORDS) {
    if (new RegExp(`\\b${escapeRegExp(kw)}\\b`, 'i').test(text)) return kw;
  }
  return null;
}

function extractTitle(text: string): string | null {
  const m = /(?:job title|role|position)\s*[:-]\s*(.+)/i.exec(text);
  if (m) return m[1].trim().split('\n')[0].slice(0, 80);
  const firstLine = text.trim().split('\n')[0].trim();
  return firstLine.length > 0 && firstLine.length <= 80 ? firstLine : null;
}

function inferDomain(foundSkills: string[], text: string): string | null {
  const scores: Record<string, number> = Object.fromEntries(Object.keys(SKILL_DOMAINS).map((d) => [d, 0]));
  for (const skill of foundSkills) {
    for (const [domain, skills] of Object.entries(SKILL_DOMAINS)) {
      if (skills.includes(skill)) scores[domain] += 1;
    }
  }
  for (const [domain, titles] of Object.entries(DOMAIN_TITLES)) {
    for (const title of titles) {
      if (new RegExp(`\\b${escapeRegExp(title)}\\b`, 'i').test(text)) scores[domain] += 3;
    }
  }
  let bestDomain: string | null = null;
  let bestScore = 0;
  for (const [domain, score] of Object.entries(scores)) {
    if (score > bestScore) {
      bestScore = score;
      bestDomain = domain;
    }
  }
  return bestDomain;
}

export function parseJD(text: string): ParsedJD {
  const foundSkills = extractSkills(text);
  const [required, niceToHave] = splitRequiredVsPreferred(text, foundSkills);
  const [minExp, maxExp] = extractExperience(text);

  return {
    title: extractTitle(text),
    inferred_domain: inferDomain(foundSkills, text),
    seniority: extractSeniority(text),
    required_skills: required,
    nice_to_have_skills: niceToHave,
    min_experience_years: minExp,
    max_experience_years: maxExp,
    min_education_level: extractEducation(text),
    location: extractLocation(text),
    raw_text: text,
  };
}
