"""Rule-based JD understanding.

Deliberately avoids free-form LLM generation for structured field extraction:
every field below is produced by a deterministic regex / dictionary lookup
over the JD text, so the output is fully traceable back to the source text
(no hallucinated requirements). This is the same design choice that keeps
downstream explanations grounded (see ranking.py).
"""
import re

from app.schemas import ParsedJD
from app.skills_taxonomy import (
    ALL_SKILLS,
    DOMAIN_TITLES,
    EDUCATION_LEVELS,
    INDIAN_CITIES,
    SKILL_DOMAINS,
)

# Longest skill names first so multi-word skills (e.g. "Machine Learning")
# are matched before a shorter substring skill could steal the match.
_SKILLS_BY_LENGTH = sorted(ALL_SKILLS, key=len, reverse=True)
_SKILL_PATTERNS = [
    (skill, re.compile(r"(?<![\w+#.])" + re.escape(skill) + r"(?![\w])", re.IGNORECASE))
    for skill in _SKILLS_BY_LENGTH
]

_PREFERRED_SECTION_MARKERS = re.compile(
    r"(nice.to.have|good.to.have|preferred|bonus|plus point|added advantage)",
    re.IGNORECASE,
)
_REQUIRED_SECTION_MARKERS = re.compile(
    r"(must.have|required|mandatory|responsibilities|requirements)",
    re.IGNORECASE,
)

_EXPERIENCE_RANGE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*years", re.IGNORECASE
)
_EXPERIENCE_MIN_RE = re.compile(
    r"(?:minimum|at least|min\.?)?\s*(\d+(?:\.\d+)?)\s*\+?\s*years", re.IGNORECASE
)

_EDUCATION_KEYWORDS: dict[str, str] = {
    "phd": "PhD", "ph.d": "PhD", "doctorate": "PhD",
    "master's": "Master's", "masters": "Master's", "m.tech": "Master's",
    "mtech": "Master's", "mba": "Master's", "m.sc": "Master's", "ms ": "Master's",
    "bachelor's": "Bachelor's", "bachelors": "Bachelor's", "b.tech": "Bachelor's",
    "btech": "Bachelor's", "b.e": "Bachelor's", "be ": "Bachelor's",
    "b.sc": "Bachelor's", "graduate": "Bachelor's", "undergraduate": "Bachelor's",
    "diploma": "Diploma",
}

_SENIORITY_KEYWORDS = [
    "Intern", "Junior", "Associate", "Senior", "Lead", "Staff", "Principal",
    "Manager", "Director", "Head", "VP",
]


def _extract_skills(text: str) -> list[str]:
    found = []
    for skill, pattern in _SKILL_PATTERNS:
        if pattern.search(text):
            found.append(skill)
    return found


def _split_required_vs_preferred(text: str, found_skills: list[str]) -> tuple[list[str], list[str]]:
    """Classify each found skill as required or nice-to-have based on which
    labelled section of the JD it appears closest to. Falls back to treating
    everything as required if no preferred-section markers exist at all."""
    if not _PREFERRED_SECTION_MARKERS.search(text):
        return found_skills, []

    pref_start = _PREFERRED_SECTION_MARKERS.search(text).start()
    required, nice_to_have = [], []
    for skill, pattern in _SKILL_PATTERNS:
        if skill not in found_skills:
            continue
        m = pattern.search(text)
        if m and m.start() >= pref_start:
            nice_to_have.append(skill)
        else:
            required.append(skill)
    return required, nice_to_have


def _extract_experience(text: str) -> tuple[float | None, float | None]:
    range_match = _EXPERIENCE_RANGE_RE.search(text)
    if range_match:
        return float(range_match.group(1)), float(range_match.group(2))
    min_match = _EXPERIENCE_MIN_RE.search(text)
    if min_match:
        return float(min_match.group(1)), None
    return None, None


def _extract_education(text: str) -> str | None:
    lowered = text.lower()
    best_level = None
    best_rank = -1
    for kw, level in _EDUCATION_KEYWORDS.items():
        if kw in lowered:
            rank = EDUCATION_LEVELS.index(level)
            # Prefer the lowest-ranked (most permissive) explicit mention,
            # since JDs usually state a minimum requirement, e.g.
            # "Bachelor's degree required, Master's preferred" -> Bachelor's.
            if best_level is None or rank < best_rank:
                best_level = level
                best_rank = rank
    return best_level


def _extract_location(text: str) -> str | None:
    for city in INDIAN_CITIES:
        if re.search(r"\b" + re.escape(city) + r"\b", text, re.IGNORECASE):
            return city
    return None


def _extract_seniority(text: str) -> str | None:
    for kw in _SENIORITY_KEYWORDS:
        if re.search(r"\b" + re.escape(kw) + r"\b", text, re.IGNORECASE):
            return kw
    return None


def _extract_title(text: str) -> str | None:
    m = re.search(r"(?:job title|role|position)\s*[:\-]\s*(.+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip().splitlines()[0][:80]
    first_line = text.strip().splitlines()[0].strip()
    return first_line[:80] if 0 < len(first_line) <= 80 else None


def _infer_domain(found_skills: list[str], text: str) -> str | None:
    # Domain with the most matched skills wins; ties broken by title keyword hit.
    scores = {domain: 0 for domain in SKILL_DOMAINS}
    for skill in found_skills:
        for domain, skills in SKILL_DOMAINS.items():
            if skill in skills:
                scores[domain] += 1

    for domain, titles in DOMAIN_TITLES.items():
        for title in titles:
            if re.search(r"\b" + re.escape(title) + r"\b", text, re.IGNORECASE):
                scores[domain] += 3

    best_domain = max(scores, key=scores.get)
    return best_domain if scores[best_domain] > 0 else None


def parse_jd(text: str) -> ParsedJD:
    found_skills = _extract_skills(text)
    required, nice_to_have = _split_required_vs_preferred(text, found_skills)
    min_exp, max_exp = _extract_experience(text)

    return ParsedJD(
        title=_extract_title(text),
        inferred_domain=_infer_domain(found_skills, text),
        seniority=_extract_seniority(text),
        required_skills=required,
        nice_to_have_skills=nice_to_have,
        min_experience_years=min_exp,
        max_experience_years=max_exp,
        min_education_level=_extract_education(text),
        location=_extract_location(text),
        raw_text=text,
    )
