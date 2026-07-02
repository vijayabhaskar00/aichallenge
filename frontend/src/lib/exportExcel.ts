// Client-side port of backend/app/export.py using SheetJS (xlsx), since
// there's no backend to build the workbook server-side. The free/community
// build of SheetJS doesn't write cell fill colors, so this keeps the
// two-sheet structure, column widths, and frozen header row from the
// original, but drops the header/flag-row background colors.
import * as XLSX from 'xlsx';
import type { ParsedJD, RankedCandidate } from '../types';

const COLUMNS: [string, number][] = [
  ['Rank', 6], ['Candidate ID', 12], ['Full Name', 20], ['Email', 26],
  ['Phone', 16], ['Location', 14], ['Current Title', 26], ['Experience (yrs)', 14],
  ['Education', 16], ['Education Field', 20], ['Skills', 45],
  ['Matched Required Skills', 35], ['Missing Required Skills', 35],
  ['Final Score', 12], ['Skill Match', 12], ['Experience Fit', 12],
  ['Education Fit', 12], ['Semantic Relevance', 14], ['Data Quality', 12],
  ['Quality Flags', 40], ['Expected CTC (Lakhs)', 16], ['Notice Period (days)', 16],
  ['Explanation', 80],
];

export function exportRankedToExcel(jd: ParsedJD, results: RankedCandidate[], totalConsidered: number) {
  const wb = XLSX.utils.book_new();

  const summaryRows: [string, string][] = [
    ['Field', 'Value'],
    ['Generated at', new Date().toISOString().slice(0, 19)],
    ['JD title', jd.title || '-'],
    ['Inferred domain', jd.inferred_domain || '-'],
    ['Seniority', jd.seniority || '-'],
    ['Location requirement', jd.location || '-'],
    ['Min experience (yrs)', jd.min_experience_years !== null ? String(jd.min_experience_years) : '-'],
    ['Max experience (yrs)', jd.max_experience_years !== null ? String(jd.max_experience_years) : '-'],
    ['Min education level', jd.min_education_level || '-'],
    ['Required skills', jd.required_skills.join(', ') || '-'],
    ['Nice-to-have skills', jd.nice_to_have_skills.join(', ') || '-'],
    ['Candidates considered', String(totalConsidered)],
    ['Candidates returned', String(results.length)],
  ];
  const summarySheet = XLSX.utils.aoa_to_sheet(summaryRows);
  summarySheet['!cols'] = [{ wch: 26 }, { wch: 90 }];
  XLSX.utils.book_append_sheet(wb, summarySheet, 'Search Summary');

  const header = COLUMNS.map(([name]) => name);
  const rows = results.map((c, i) => [
    i + 1, c.candidate_id, c.full_name, c.email, c.phone, c.location,
    c.current_title, c.total_experience_years, c.education_level, c.education_field,
    c.skills.join(', '),
    c.skill_detail.matched_required.join(', '),
    c.skill_detail.missing_required.join(', '),
    c.score.final_score, c.score.skill_match, c.score.experience_fit,
    c.score.education_fit, c.score.semantic_relevance, c.score.data_quality,
    c.quality_flags.map((f) => `[${f.severity}] ${f.message}`).join('; '),
    c.expected_ctc_lakhs, c.notice_period_days,
    c.explanation.join(' | '),
  ]);
  const rankedSheet = XLSX.utils.aoa_to_sheet([header, ...rows]);
  rankedSheet['!cols'] = COLUMNS.map(([, width]) => ({ wch: width }));
  rankedSheet['!freeze'] = { xSplit: 0, ySplit: 1 };
  XLSX.utils.book_append_sheet(wb, rankedSheet, 'Ranked Candidates');

  const filename = `ranked_candidates_${(jd.title || 'jd').trim().replace(/\s+/g, '_').slice(0, 40)}.xlsx`;
  XLSX.writeFile(wb, filename);
}
