# Redrob Hackathon — Candidate Ranker

Ranks the 100K-candidate pool against the Senior AI Engineer JD and produces
the top-100 submission CSV. Pure Python standard library — no ML libraries,
no GPU, no network calls during ranking.

## Reproduce

```bash
cd ranker
# no install needed — stdlib only, see requirements.txt
python rank.py --candidates ./data/candidates.jsonl.gz --out ./submission.csv
```

The full 100K-candidate pool is committed to the repo at
`data/candidates.jsonl.gz` (~54MB gzipped — the uncompressed ~465MB file
exceeds GitHub's 100MB per-file limit, so only the gzipped copy is tracked).
`rank.py` reads `.jsonl.gz` directly; point `--candidates` at a plain
`.jsonl` path too if you'd rather use an uncompressed copy. On the full
100,000-row pool this completes in ~60-90 seconds on a 4-core CPU-only
machine, peak RAM under 100MB — far inside the 5-minute / 16GB / CPU-only /
no-network budget in `spec/submission_spec.md` Section 3.

Validate the output against the official format checker:

```bash
python spec/validate_submission.py submission.csv
```

### Quick smoke test (no full dataset needed)

```bash
python rank.py --candidates data/sample_candidates.jsonl --out /tmp/sample_submission.csv --top-n 20
```

`data/sample_candidates.jsonl` is the bundled 50-candidate reference set
(same schema as the full pool) — this is what a sandbox deployment
(Section 10.5) should run against.

## How it works

```
rank.py
  ├─ jd_requirements.py   Senior AI Engineer JD encoded as structured rules:
  │                       required/nice-to-have skill keyword groups, the
  │                       JD's explicit "do NOT want" disqualifier list,
  │                       location tiers, consulting-firm list, experience band
  ├─ features.py          flattens each candidate JSON record into the
  │                       features scoring needs (skill-group matches with an
  │                       endorsement+duration trust score, title/career
  │                       trajectory, disqualifier flags, location, behavioral
  │                       signals) — strips aspirational language ("looking to
  │                       learn X") before it can be credited as evidence
  ├─ honeypot.py           internal-consistency checks (experience-history
  │                       math, "expert" skills with near-zero tracked
  │                       duration, overlapping jobs, broken education
  │                       timelines) — flags candidates as honeypots only on
  │                       two-or-more corroborating signals, to keep false
  │                       positives low
  ├─ scoring.py            5 weighted components (skill / title+career /
  │                       experience / location / education) combined
  │                       additively, then two multiplicative modifiers:
  │                       JD-disqualifier penalty and behavioral-availability
  │                       modifier. Honeypots are forced near-zero regardless.
  └─ reasoning.py          assembles the CSV's `reasoning` column from the
                          same computed facts — template-based, not an LLM
                          call — so every claim is traceable to a real field
```

See the root `submission_metadata.yaml` → `methodology_summary` for the
condensed version, and `spec/job_description.md` / `spec/submission_spec.md`
for the source documents every rule in `jd_requirements.py` traces back to.

## Design notes worth knowing before an interview about this

- **Why multiplicative disqualifiers, not more additive weight?** Additive
  scoring lets a strong skill match paper over a hard JD disqualifier (e.g. a
  keyword-stuffed profile with a "Marketing Manager" title). The JD says
  explicitly: "not a fit, no matter how perfect their skill list looks."
  Multiplying enforces that; adding doesn't.
- **Why filter aspirational language?** Testing against the 50-candidate
  sample surfaced a real false positive: a candidate whose profile said
  "looking to go deeper on distributed systems" was getting skill credit for
  distributed systems experience they don't have. `features.py` strips
  sentences containing aspiration phrases before skill-group matching.
- **Why two full passes over the file?** Pass 1 finds the max
  `last_active_date` across the pool and uses that as the recency reference
  ("now") instead of the wall-clock date, so behavioral-recency scoring
  doesn't silently drift if Stage-3 reproduction happens weeks or months
  after submission. Pass 2 does the actual scoring. Both passes are cheap
  (sequential JSON-line parsing); the two-pass design keeps peak memory at
  O(top_n) detailed records instead of holding all 100K in memory at once.
- **Honeypot threshold is intentionally conservative.** A wrongly-excluded
  strong candidate costs NDCG just as much as a wrongly-included honeypot
  risks the >10%-in-top-100 disqualification gate — so the detector requires
  two corroborating signals (or one extreme one) before hard-flagging.
