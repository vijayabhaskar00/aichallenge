"""Loads the candidate pool once at process startup and keeps a cached
TF-IDF index over it for semantic-ish relevance scoring.

Swapping in a real dataset later is a one-line change: point CANDIDATES_CSV
at the real export (same column schema) and restart the service.
"""
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

CANDIDATES_CSV = Path(__file__).parent / "data" / "candidates.csv"

REQUIRED_COLUMNS = [
    "candidate_id", "full_name", "email", "phone", "location", "current_title",
    "domain", "total_experience_years", "age", "education_level",
    "education_field", "skills", "past_companies", "summary",
    "resume_last_updated", "expected_ctc_lakhs", "notice_period_days",
]


class CandidateStore:
    def __init__(self, csv_path: Path = CANDIDATES_CSV):
        self.df = pd.read_csv(csv_path, dtype=str)
        self._coerce_types()
        self._build_text_corpus()
        self._build_tfidf_index()
        self._flag_duplicate_profiles()

    def _coerce_types(self):
        self.df["total_experience_years"] = pd.to_numeric(
            self.df["total_experience_years"], errors="coerce"
        )
        self.df["age"] = pd.to_numeric(self.df["age"], errors="coerce")
        self.df["expected_ctc_lakhs"] = pd.to_numeric(
            self.df["expected_ctc_lakhs"], errors="coerce"
        )
        self.df["notice_period_days"] = pd.to_numeric(
            self.df["notice_period_days"], errors="coerce"
        )
        self.df["skills"] = self.df["skills"].fillna("")
        self.df["skills_list"] = self.df["skills"].apply(
            lambda s: [x.strip() for x in s.split(",") if x.strip()]
        )

    def _build_text_corpus(self):
        self.df["_corpus_text"] = (
            self.df["current_title"].fillna("") + " "
            + self.df["skills"].fillna("") + " "
            + self.df["summary"].fillna("") + " "
            + self.df["education_field"].fillna("")
        )

    def _build_tfidf_index(self):
        self.vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), max_features=5000
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.df["_corpus_text"])

    def _flag_duplicate_profiles(self):
        # Near-duplicate detection: identical normalized summary text shared
        # across multiple candidate_ids strongly suggests copy-pasted /
        # templated resumes rather than genuinely distinct profiles.
        normalized = self.df["summary"].fillna("").str.strip().str.lower()
        dup_counts = normalized.value_counts()
        self.df["_is_duplicate_profile"] = normalized.map(dup_counts).gt(1)

    def size(self) -> int:
        return len(self.df)


_store: CandidateStore | None = None


def get_store() -> CandidateStore:
    global _store
    if _store is None:
        _store = CandidateStore()
    return _store
