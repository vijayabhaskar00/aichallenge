#!/usr/bin/env python3
"""Produces the top-100 ranked candidate CSV for the Redrob hackathon.

    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Reads candidates.jsonl (or .jsonl.gz), scores every candidate against the
Senior AI Engineer JD (ranker/jd_requirements.py) with a rule-based, no-ML,
no-network, CPU-only scorer (ranker/scoring.py), and writes the top 100 as
candidate_id,rank,score,reasoning per submission_spec.md Section 2.

Two full passes over the file: the first calibrates a "now" reference date
from the max last_active_date actually observed in the pool (so recency
scoring doesn't depend on the wall clock the reproduction happens to run
on); the second scores every candidate and keeps a bounded top-N heap. Peak
memory stays at O(top_n) detailed records + O(pool_size) lightweight
(score, id) pairs — no need to hold all 100K full candidate records at once.
"""
import argparse
import csv
import gzip
import heapq
import json
import sys
import time
from datetime import date
from pathlib import Path

from ranker.features import extract_features
from ranker.honeypot import assess_honeypot
from ranker.reasoning import generate_reasoning
from ranker.scoring import score_candidate

TOP_N = 100


def _open(path: str):
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, "r", encoding="utf-8")


def _candidate_id_numeric(candidate_id: str) -> int:
    try:
        return int(candidate_id.split("_")[1])
    except (IndexError, ValueError):
        return 0


def find_reference_date(path: str) -> date:
    max_date = date(2000, 1, 1)
    with _open(path) as f:
        for line in f:
            if not line.strip():
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            s = c.get("redrob_signals", {}).get("last_active_date")
            if s:
                try:
                    y, m, d = s.split("-")
                    dt = date(int(y), int(m), int(d))
                    if dt > max_date:
                        max_date = dt
                except (ValueError, TypeError):
                    pass
    return max_date


def rank_all(path: str, now: date, top_n: int = TOP_N):
    heap = []  # entries: (final_score, -candidate_id_numeric, candidate_id, features, score_result)
    total = 0
    honeypot_count = 0

    with _open(path) as f:
        for line in f:
            if not line.strip():
                continue
            candidate = json.loads(line)
            total += 1

            features = extract_features(candidate, now)
            hp = assess_honeypot(candidate)
            if hp.is_honeypot:
                honeypot_count += 1
            result = score_candidate(features, hp.score, hp.is_honeypot)

            cid = features["candidate_id"]
            key = (result.final_score, -_candidate_id_numeric(cid))

            entry = (key[0], key[1], cid, features, result)
            if len(heap) < top_n:
                heapq.heappush(heap, entry)
            elif entry > heap[0]:
                heapq.heapreplace(heap, entry)

    return heap, total, honeypot_count


def build_rows(heap, top_n: int = TOP_N):
    ranked = sorted(heap, key=lambda e: (-e[0], _candidate_id_numeric(e[2])))
    ranked = ranked[:top_n]

    rows = []
    n = len(ranked)
    for i, (final_score, _neg_id, cid, features, result) in enumerate(ranked):
        rank = i + 1
        if rank <= max(1, n // 5):
            tone = "confident"
        elif rank <= max(1, (3 * n) // 5):
            tone = "balanced"
        else:
            tone = "hedged"
        reasoning = generate_reasoning(cid, features, result, tone)
        rows.append((cid, rank, f"{final_score:.4f}", reasoning))
    return rows


def write_csv(rows, out_path: str):
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for row in rows:
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl or .jsonl.gz")
    parser.add_argument("--out", required=True, help="Path to write the ranked submission CSV")
    parser.add_argument("--top-n", type=int, default=TOP_N)
    args = parser.parse_args()

    if not Path(args.candidates).exists():
        print(f"error: candidates file not found: {args.candidates}", file=sys.stderr)
        sys.exit(1)

    t0 = time.time()
    now = find_reference_date(args.candidates)
    print(f"[rank.py] reference date (max last_active_date in pool): {now}", file=sys.stderr)

    heap, total, honeypot_count = rank_all(args.candidates, now, args.top_n)
    print(f"[rank.py] scored {total} candidates, flagged {honeypot_count} as honeypots", file=sys.stderr)

    rows = build_rows(heap, args.top_n)
    write_csv(rows, args.out)

    elapsed = time.time() - t0
    print(f"[rank.py] wrote {len(rows)} rows to {args.out} in {elapsed:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
