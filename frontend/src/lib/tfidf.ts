// Minimal TF-IDF + cosine similarity, mirroring sklearn's TfidfVectorizer
// defaults closely enough for our purposes: English stopwords removed,
// unigrams+bigrams, smooth IDF, L2-normalized vectors, capped vocabulary.
const ENGLISH_STOPWORDS = new Set([
  'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and',
  'any', 'are', 'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below',
  'between', 'both', 'but', 'by', 'can', 'did', 'do', 'does', 'doing', 'down',
  'during', 'each', 'few', 'for', 'from', 'further', 'had', 'has', 'have',
  'having', 'he', 'her', 'here', 'hers', 'herself', 'him', 'himself', 'his',
  'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'itself', 'just', 'me',
  'more', 'most', 'my', 'myself', 'no', 'nor', 'not', 'now', 'of', 'off', 'on',
  'once', 'only', 'or', 'other', 'our', 'ours', 'ourselves', 'out', 'over',
  'own', 'same', 'she', 'should', 'so', 'some', 'such', 'than', 'that', 'the',
  'their', 'theirs', 'them', 'themselves', 'then', 'there', 'these', 'they',
  'this', 'those', 'through', 'to', 'too', 'under', 'until', 'up', 'very',
  'was', 'we', 'were', 'what', 'when', 'where', 'which', 'while', 'who',
  'whom', 'why', 'will', 'with', 'you', 'your', 'yours', 'yourself', 'yourselves',
]);

const MAX_FEATURES = 5000;

function tokenize(text: string): string[] {
  return (text.toLowerCase().match(/[a-z0-9][a-z0-9+#.]*/g) || []).filter(
    (t) => !ENGLISH_STOPWORDS.has(t) && t.length > 1
  );
}

function ngrams(tokens: string[]): string[] {
  const out: string[] = [...tokens];
  for (let i = 0; i < tokens.length - 1; i++) {
    out.push(`${tokens[i]} ${tokens[i + 1]}`);
  }
  return out;
}

export interface TfidfIndex {
  vocabulary: string[];
  idf: Float64Array;
  docVectors: Float64Array[]; // L2-normalized, aligned with `vocabulary`
}

export function buildTfidfIndex(documents: string[]): TfidfIndex {
  const docTermCounts: Map<string, number>[] = documents.map((doc) => {
    const counts = new Map<string, number>();
    for (const term of ngrams(tokenize(doc))) {
      counts.set(term, (counts.get(term) || 0) + 1);
    }
    return counts;
  });

  const docFreq = new Map<string, number>();
  for (const counts of docTermCounts) {
    for (const term of counts.keys()) {
      docFreq.set(term, (docFreq.get(term) || 0) + 1);
    }
  }

  const vocabulary = [...docFreq.entries()]
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))
    .slice(0, MAX_FEATURES)
    .map(([term]) => term)
    .sort();

  const termIndex = new Map(vocabulary.map((t, i) => [t, i]));
  const n = documents.length;
  const idf = new Float64Array(vocabulary.length);
  vocabulary.forEach((term, i) => {
    const df = docFreq.get(term) || 0;
    idf[i] = Math.log((1 + n) / (1 + df)) + 1; // smooth idf, sklearn default
  });

  const docVectors: Float64Array[] = docTermCounts.map((counts) => {
    const vec = new Float64Array(vocabulary.length);
    for (const [term, tf] of counts.entries()) {
      const i = termIndex.get(term);
      if (i !== undefined) vec[i] = tf * idf[i];
    }
    let norm = 0;
    for (let i = 0; i < vec.length; i++) norm += vec[i] * vec[i];
    norm = Math.sqrt(norm) || 1;
    for (let i = 0; i < vec.length; i++) vec[i] /= norm;
    return vec;
  });

  return { vocabulary, idf, docVectors };
}

export function vectorizeQuery(index: TfidfIndex, text: string): Float64Array {
  const termIndex = new Map(index.vocabulary.map((t, i) => [t, i]));
  const counts = new Map<string, number>();
  for (const term of ngrams(tokenize(text))) {
    counts.set(term, (counts.get(term) || 0) + 1);
  }
  const vec = new Float64Array(index.vocabulary.length);
  for (const [term, tf] of counts.entries()) {
    const i = termIndex.get(term);
    if (i !== undefined) vec[i] = tf * index.idf[i];
  }
  let norm = 0;
  for (let i = 0; i < vec.length; i++) norm += vec[i] * vec[i];
  norm = Math.sqrt(norm) || 1;
  for (let i = 0; i < vec.length; i++) vec[i] /= norm;
  return vec;
}

export function cosineSimilarity(a: Float64Array, b: Float64Array): number {
  let dot = 0;
  for (let i = 0; i < a.length; i++) dot += a[i] * b[i];
  return dot; // both vectors are already L2-normalized
}
