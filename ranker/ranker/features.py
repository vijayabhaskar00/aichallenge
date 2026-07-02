"""Flattens a raw candidate JSON record (candidate_schema.json) into the
engineered features scoring.py needs. Pure-Python, no ML libraries — this
has to run over 100K records in well under the 5-minute compute budget.
"""
import re
from dataclasses import dataclass, field
from datetime import date

from ranker import jd_requirements as jd

PROFICIENCY_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2, "expert": 3}

# Phrases that signal aspiration/interest rather than actual experience —
# "looking to go deeper on distributed systems" is not evidence of having
# distributed-systems experience. Sentences containing these are dropped
# before skill-group keyword matching so wishful language can't buy score.
ASPIRATION_PHRASES = [
    "looking to", "want to", "interested in", "hope to", "aspiring",
    "planning to", "would like to", "eager to learn", "keen to learn",
    "self-learner level", "hoping to", "excited to learn", "haven't done it",
    "not yet in a professional capacity", "side project",
]
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _strip_aspirational_sentences(text: str) -> str:
    sentences = _SENTENCE_SPLIT_RE.split(text)
    kept = [s for s in sentences if not any(p in s.lower() for p in ASPIRATION_PHRASES)]
    return " ".join(kept)


def _lower(s) -> str:
    return (s or "").lower()


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))
    except (ValueError, TypeError):
        return None


@dataclass
class SkillGroupMatch:
    matched: bool = False
    trust: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)


def _skill_trust(skill: dict) -> float:
    """0..1 confidence that a listed skill reflects real, used experience —
    the 'endorsement-and-duration trust multiplier' that keeps a bare skill
    tag from scoring as high as a skill backed by months of use and peer
    endorsement. This is the direct countermeasure to keyword-stuffed skill
    lists (submission_spec.md Section 7 / job_description.md final note)."""
    proficiency = PROFICIENCY_RANK.get(skill.get("proficiency"), 0)
    duration = skill.get("duration_months") or 0
    endorsements = skill.get("endorsements") or 0
    duration_component = min(1.0, duration / 30.0)  # saturates at 2.5 years
    endorsement_component = min(1.0, endorsements / 15.0)
    proficiency_component = proficiency / 3.0
    return round(
        0.15
        + 0.40 * duration_component
        + 0.25 * proficiency_component
        + 0.20 * endorsement_component,
        4,
    )


def _match_skill_group(keywords: list[str], text_blob: str, skills_by_name: dict) -> SkillGroupMatch:
    result = SkillGroupMatch()
    best_trust = 0.0
    for kw in keywords:
        if kw not in text_blob:
            continue
        result.matched = True
        result.matched_keywords.append(kw)
        # Prefer trust from an actual tracked skill entry if one matches this keyword.
        entry_trust = 0.0
        for name, skill in skills_by_name.items():
            if kw in name or name in kw:
                entry_trust = max(entry_trust, _skill_trust(skill))
        # A bare text mention (in summary/career description, not the skills list)
        # still counts as evidence, just weaker than a tracked skill entry.
        best_trust = max(best_trust, entry_trust if entry_trust > 0 else 0.4)
    result.trust = round(best_trust, 4)
    return result


def _company_is_consulting(company: str) -> bool:
    c = _lower(company)
    return any(firm in c for firm in jd.CONSULTING_FIRMS)


def _title_seniority_rank(title: str) -> int:
    t = _lower(title)
    rank = -1
    for i, word in enumerate(jd.TITLE_SENIORITY_LADDER):
        if word in t:
            rank = i
    return rank


def extract_features(candidate: dict, now: date) -> dict:
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", []) or []
    education = candidate.get("education", []) or []
    skills = candidate.get("skills", []) or []
    certifications = candidate.get("certifications", []) or []
    signals = candidate.get("redrob_signals", {})

    skills_by_name = {_lower(s.get("name")): s for s in skills if s.get("name")}

    text_parts = [
        profile.get("headline", ""), profile.get("summary", ""),
        profile.get("current_title", ""), profile.get("current_industry", ""),
    ]
    for j in career:
        text_parts += [j.get("title", ""), j.get("description", ""), j.get("industry", "")]
    text_parts += [s.get("name", "") for s in skills]
    text_parts += [c.get("name", "") for c in certifications]
    text_blob = _lower(" \n ".join(p for p in text_parts if p))
    # Evidence-only view of the text, with aspirational/wishful sentences
    # ("looking to go deeper on X") removed — used for anything that grants
    # score credit. The unfiltered text_blob is kept for softer signals
    # (disqualifier keyword checks) where a false negative is cheaper than
    # a false positive.
    evidence_blob = _strip_aspirational_sentences(text_blob)

    # --- Required / nice-to-have skill groups -------------------------------------
    required_matches = {
        group: _match_skill_group(kws, evidence_blob, skills_by_name)
        for group, kws in jd.REQUIRED_SKILL_GROUPS.items()
    }
    # Elasticsearch/OpenSearch are ambiguous (as common for plain log search as
    # for ML retrieval) — only credit them toward vector_db_hybrid_search if a
    # retrieval-context keyword also shows up somewhere in this candidate's text.
    has_retrieval_context = any(kw in evidence_blob for kw in jd.RETRIEVAL_CONTEXT_KEYWORDS)
    if has_retrieval_context:
        ambiguous_match = _match_skill_group(jd.AMBIGUOUS_SEARCH_KEYWORDS, evidence_blob, skills_by_name)
        if ambiguous_match.matched:
            vs = required_matches["vector_db_hybrid_search"]
            vs.matched = True
            vs.matched_keywords += ambiguous_match.matched_keywords
            vs.trust = max(vs.trust, ambiguous_match.trust * 0.7)  # discounted vs. an unambiguous match
    nice_matches = {
        group: _match_skill_group(kws, evidence_blob, skills_by_name)
        for group, kws in jd.NICE_TO_HAVE_SKILL_GROUPS.items()
    }

    production_system_evidence = any(kw in evidence_blob for kw in jd.PRODUCTION_SYSTEM_KEYWORDS)
    deployment_evidence = any(kw in evidence_blob for kw in jd.DEPLOYMENT_EVIDENCE_KEYWORDS)

    # --- Title / career trajectory -------------------------------------------------
    current_title = profile.get("current_title", "")
    title_is_ml_ai = any(kw in _lower(current_title) for kw in jd.ML_AI_TITLE_KEYWORDS)
    title_is_non_fit = any(kw in _lower(current_title) for kw in jd.NON_FIT_TITLE_KEYWORDS)

    years_in_ml_ai_roles = sum(
        (j.get("duration_months") or 0) for j in career
        if any(kw in _lower(j.get("title", "")) for kw in jd.ML_AI_TITLE_KEYWORDS)
        or any(kw in _lower(j.get("description", "")) for kw in jd.PRODUCTION_SYSTEM_KEYWORDS)
    ) / 12.0

    product_months = sum((j.get("duration_months") or 0) for j in career if not _company_is_consulting(j.get("company", "")))
    consulting_months = sum((j.get("duration_months") or 0) for j in career if _company_is_consulting(j.get("company", "")))
    all_consulting_career = len(career) > 0 and product_months == 0 and consulting_months > 0

    dated_career = sorted(
        (j for j in career if j.get("start_date")),
        key=lambda j: j["start_date"],
    )
    current_job = next((j for j in career if j.get("is_current")), dated_career[-1] if dated_career else None)
    no_recent_coding = bool(
        current_job
        and any(kw in _lower(current_job.get("title", "")) for kw in jd.NO_CODE_LEADERSHIP_TITLE_KEYWORDS)
        and (current_job.get("duration_months") or 0) >= 18
    )

    research_titles = [j for j in career if any(kw in _lower(j.get("title", "")) + " " + _lower(j.get("industry", "")) for kw in jd.RESEARCH_ONLY_KEYWORDS)]
    pure_research_no_production = bool(career) and len(research_titles) == len(career) and not deployment_evidence

    cv_speech_robotics_only = (
        any(kw in text_blob for kw in jd.CV_SPEECH_ROBOTICS_KEYWORDS)
        and not any(kw in text_blob for kw in jd.NLP_IR_KEYWORDS)
    )

    github_score = signals.get("github_activity_score")
    has_external_validation = any(kw in text_blob for kw in jd.OSS_EXTERNAL_VALIDATION_KEYWORDS) or (github_score is not None and github_score > 20)
    years_exp = profile.get("years_of_experience") or 0
    closed_source_only_5yr = years_exp >= 5 and not has_external_validation

    wrapper_skill_recent = any(
        kw in name and (skill.get("duration_months") or 0) < 12
        for name, skill in skills_by_name.items() for kw in jd.RECENT_LLM_WRAPPER_SKILLS if kw in name
    )
    pre_llm_ml_evidence = any(
        kw in name and (skill.get("duration_months") or 0) >= 24
        for name, skill in skills_by_name.items() for kw in jd.PRE_LLM_ML_EVIDENCE_KEYWORDS if kw in name
    ) or any(kw in text_blob for kw in jd.PRE_LLM_ML_EVIDENCE_KEYWORDS)
    infra_evidence = required_matches["embeddings_retrieval"].matched or required_matches["vector_db_hybrid_search"].matched
    langchain_wrapper_only = wrapper_skill_recent and not pre_llm_ml_evidence and not infra_evidence

    # Title-chasing: rising seniority word across different companies, each stint short.
    title_chase_transitions = 0
    for i in range(len(dated_career) - 1):
        j1, j2 = dated_career[i], dated_career[i + 1]
        if j1.get("company") == j2.get("company"):
            continue
        r1, r2 = _title_seniority_rank(j1.get("title", "")), _title_seniority_rank(j2.get("title", ""))
        if r2 > r1 and (j1.get("duration_months") or 999) < 18:
            title_chase_transitions += 1
    title_chasing = title_chase_transitions >= 2

    # --- Location --------------------------------------------------------------
    location = _lower(profile.get("location", ""))
    country = _lower(profile.get("country", ""))
    is_india = country in ("india", "in", "")  # some records may omit country for India

    # --- Education (light signal; JD doesn't emphasize formal education) -------
    field_relevant = any(
        kw in _lower(e.get("field_of_study", ""))
        for e in education
        for kw in ("computer science", "engineering", "statistics", "mathematics", "data science", "machine learning", "information")
    )
    best_tier = None
    for e in education:
        t = e.get("tier")
        if t and t != "unknown":
            if best_tier is None or t < best_tier:  # tier_1 sorts before tier_2 etc lexically
                best_tier = t

    # --- Behavioral / Redrob signals --------------------------------------------
    last_active = _parse_date(signals.get("last_active_date"))
    days_since_active = (now - last_active).days if last_active else 9999

    return {
        "candidate_id": candidate.get("candidate_id"),
        "current_title": current_title,
        "current_company": profile.get("current_company", ""),
        "years_of_experience": years_exp,
        "location_raw": profile.get("location", ""),
        "country_raw": profile.get("country", ""),
        "location": location,
        "is_india": is_india,
        "willing_to_relocate": bool(signals.get("willing_to_relocate")),
        "required_matches": required_matches,
        "nice_matches": nice_matches,
        "production_system_evidence": production_system_evidence,
        "deployment_evidence": deployment_evidence,
        "title_is_ml_ai": title_is_ml_ai,
        "title_is_non_fit": title_is_non_fit,
        "years_in_ml_ai_roles": years_in_ml_ai_roles,
        "product_months": product_months,
        "consulting_months": consulting_months,
        "all_consulting_career": all_consulting_career,
        "no_recent_coding": no_recent_coding,
        "pure_research_no_production": pure_research_no_production,
        "cv_speech_robotics_only": cv_speech_robotics_only,
        "closed_source_only_5yr": closed_source_only_5yr,
        "langchain_wrapper_only": langchain_wrapper_only,
        "title_chasing": title_chasing,
        "field_relevant": field_relevant,
        "best_education_tier": best_tier,
        "notice_period_days": signals.get("notice_period_days"),
        "recruiter_response_rate": signals.get("recruiter_response_rate"),
        "interview_completion_rate": signals.get("interview_completion_rate"),
        "offer_acceptance_rate": signals.get("offer_acceptance_rate"),
        "open_to_work_flag": bool(signals.get("open_to_work_flag")),
        "profile_completeness_score": signals.get("profile_completeness_score"),
        "days_since_active": days_since_active,
        "github_activity_score": github_score,
        "saved_by_recruiters_30d": signals.get("saved_by_recruiters_30d"),
        "search_appearance_30d": signals.get("search_appearance_30d"),
        "applications_submitted_30d": signals.get("applications_submitted_30d"),
        "verified_email": bool(signals.get("verified_email")),
        "verified_phone": bool(signals.get("verified_phone")),
        "text_blob": text_blob,
        "current_job_title": (current_job or {}).get("title", ""),
        "current_company_name": profile.get("current_company", ""),
    }
