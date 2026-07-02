// Lightweight stand-in for Python's difflib.get_close_matches — used only
// as a fallback when an exact (case-insensitive) skill-name match fails, to
// catch near-spellings (e.g. "Node JS" vs "Node.js"). Levenshtein-ratio
// rather than difflib's Ratcliff/Obershelp algorithm, but close enough for
// this purpose.
function levenshtein(a: string, b: string): number {
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;
  const prev = new Array(n + 1);
  const curr = new Array(n + 1);
  for (let j = 0; j <= n; j++) prev[j] = j;

  for (let i = 1; i <= m; i++) {
    curr[0] = i;
    for (let j = 1; j <= n; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost);
    }
    for (let j = 0; j <= n; j++) prev[j] = curr[j];
  }
  return prev[n];
}

function ratio(a: string, b: string): number {
  const maxLen = Math.max(a.length, b.length);
  if (maxLen === 0) return 1;
  return 1 - levenshtein(a, b) / maxLen;
}

export function fuzzyMatch(target: string, candidates: string[], cutoff = 0.85): string | null {
  let best: string | null = null;
  let bestRatio = cutoff;
  for (const c of candidates) {
    const r = ratio(target, c);
    if (r >= bestRatio) {
      bestRatio = r;
      best = c;
    }
  }
  return best;
}
