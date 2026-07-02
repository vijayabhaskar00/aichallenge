// Minimal RFC4180-ish CSV parser (handles quoted fields, embedded commas,
// escaped "" quotes, and \n inside quoted fields) — enough to read the
// candidates.csv this app itself writes/ships, without pulling in a
// third-party CSV dependency.
function parseCSV(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = '';
  let inQuotes = false;
  let i = 0;

  while (i < text.length) {
    const c = text[i];
    if (inQuotes) {
      if (c === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 2;
          continue;
        }
        inQuotes = false;
        i += 1;
        continue;
      }
      field += c;
      i += 1;
      continue;
    }
    if (c === '"') {
      inQuotes = true;
      i += 1;
      continue;
    }
    if (c === ',') {
      row.push(field);
      field = '';
      i += 1;
      continue;
    }
    if (c === '\r') {
      i += 1;
      continue;
    }
    if (c === '\n') {
      row.push(field);
      rows.push(row);
      row = [];
      field = '';
      i += 1;
      continue;
    }
    field += c;
    i += 1;
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((r) => r.length > 1 || (r.length === 1 && r[0] !== ''));
}

export interface Candidate {
  candidate_id: string;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  current_title: string;
  domain: string;
  total_experience_years: number | null;
  age: number | null;
  education_level: string;
  education_field: string;
  skills: string;
  skills_list: string[];
  past_companies: string;
  summary: string;
  resume_last_updated: string;
  expected_ctc_lakhs: number | null;
  notice_period_days: number | null;
  is_duplicate_profile: boolean;
  corpus_text: string;
}

function toNumber(s: string): number | null {
  if (s === undefined || s === null || s.trim() === '') return null;
  const n = Number(s);
  return Number.isNaN(n) ? null : n;
}

export async function loadCandidates(csvUrl = `${import.meta.env.BASE_URL}candidates.csv`): Promise<Candidate[]> {
  const res = await fetch(csvUrl);
  const text = await res.text();
  const rows = parseCSV(text);
  const header = rows[0];
  const idx = Object.fromEntries(header.map((h, i) => [h, i]));

  const candidates: Candidate[] = rows.slice(1).map((r) => {
    const skills = r[idx.skills] || '';
    const skills_list = skills.split(',').map((s) => s.trim()).filter(Boolean);
    const summary = r[idx.summary] || '';
    return {
      candidate_id: r[idx.candidate_id],
      full_name: r[idx.full_name],
      email: r[idx.email],
      phone: r[idx.phone],
      location: r[idx.location],
      current_title: r[idx.current_title],
      domain: r[idx.domain],
      total_experience_years: toNumber(r[idx.total_experience_years]),
      age: toNumber(r[idx.age]),
      education_level: r[idx.education_level] || '',
      education_field: r[idx.education_field] || '',
      skills,
      skills_list,
      past_companies: r[idx.past_companies] || '',
      summary,
      resume_last_updated: r[idx.resume_last_updated] || '',
      expected_ctc_lakhs: toNumber(r[idx.expected_ctc_lakhs]),
      notice_period_days: toNumber(r[idx.notice_period_days]),
      is_duplicate_profile: false,
      corpus_text: `${r[idx.current_title] || ''} ${skills} ${summary} ${r[idx.education_field] || ''}`,
    };
  });

  // Near-duplicate detection: identical normalized summary text shared
  // across multiple candidates suggests copy-pasted/templated résumés.
  const counts = new Map<string, number>();
  for (const c of candidates) {
    const key = c.summary.trim().toLowerCase();
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  for (const c of candidates) {
    const key = c.summary.trim().toLowerCase();
    c.is_duplicate_profile = (counts.get(key) || 0) > 1;
  }

  return candidates;
}
