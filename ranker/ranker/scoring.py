"""Scoring engine.

Architecture: five weighted components (skills, title+career, experience,
location, education) combined additively into a base score, then two
multiplicative modifiers on top:

  final = (w1*skills + w2*title_career + w3*experience + w4*location + w5*education)
          * disqualifier_multiplier   # JD's explicit "do NOT want" list — compounds
          * behavioral_modifier       # can we actually reach/hire this person right now

Disqualifiers and behavioral fit are multiplicative rather than additional
weighted terms on purpose: a candidate with a perfect skill match but a
"Marketing Manager" title, or a perfect skill match who hasn't logged in for
six months, should not out-rank a solid-but-imperfect candidate who is
actually reachable and actually does this work. Additive scoring lets a
strong skills score paper over a disqualifying signal; multiplicative
scoring can't — which is the direct fix for the keyword-stuffing trap
job_description.md warns hackathon participants about explicitly.

Honeypots (ranker.honeypot) are handled outside this multiplier chain: they
get a score near zero regardless of everything else, because the ground
truth forces them to relevance tier 0 no matter how the rest of the profile
reads.
"""
from dataclasses import dataclass, field

from ranker import jd_requirements as jd

WEIGHTS = {
    "skill": 0.35,
    "title_career": 0.30,
    "experience": 0.15,
    "location": 0.12,
    "education": 0.08,
}

REQUIRED_GROUP_WEIGHTS = {
    "embeddings_retrieval": 0.32,
    "vector_db_hybrid_search": 0.32,
    "eval_frameworks": 0.24,
    "python": 0.12,
}

DISQUALIFIER_MULTIPLIERS = {
    "title_is_non_fit": (0.25, "current title reads as unrelated to AI/ML engineering"),
    "pure_research_no_production": (0.15, "career shows only research roles with no evidence of production deployment"),
    "all_consulting_career": (0.35, "entire career at IT-services/consulting firms with no product-company experience"),
    "no_recent_coding": (0.45, "current role is a non-coding leadership/architecture title held 18+ months"),
    "cv_speech_robotics_only": (0.35, "background is computer vision/speech/robotics with no NLP or information-retrieval exposure"),
    "closed_source_only_5yr": (0.55, "5+ years experience with no external validation (open source, publications, talks)"),
    "langchain_wrapper_only": (0.25, "AI experience appears limited to a recent LangChain/API-wrapper skill with no production retrieval infra or pre-LLM ML background"),
    "title_chasing": (0.5, "career shows rapid title escalation across short stints at different companies"),
}


@dataclass
class ScoreResult:
    final_score: float
    base_score: float
    component_scores: dict = field(default_factory=dict)
    disqualifiers_triggered: list[str] = field(default_factory=list)
    behavioral_modifier: float = 1.0
    matched_required_skills: dict = field(default_factory=dict)
    matched_nice_skills: dict = field(default_factory=dict)
    honeypot_score: float = 0.0
    is_honeypot: bool = False


def _score_skill(features: dict) -> float:
    required = features["required_matches"]
    required_component = sum(
        REQUIRED_GROUP_WEIGHTS[g] * required[g].trust for g in REQUIRED_GROUP_WEIGHTS
    )
    nice = features["nice_matches"]
    matched_nice_trusts = [m.trust for m in nice.values() if m.matched]
    nice_component = sum(matched_nice_trusts) / len(nice) if matched_nice_trusts else 0.0

    deploy_signals = int(features["production_system_evidence"]) + int(features["deployment_evidence"])
    deploy_bonus = deploy_signals / 2.0

    return round(min(1.0, 0.70 * required_component + 0.15 * nice_component + 0.15 * deploy_bonus), 4)


def _score_title_career(features: dict) -> float:
    if features["title_is_ml_ai"]:
        base = 0.70
    elif features["title_is_non_fit"]:
        base = 0.10
    else:
        base = 0.35
    years_exp = max(features["years_of_experience"], 1)
    relevance_ratio = min(1.0, features["years_in_ml_ai_roles"] / years_exp)
    return round(min(1.0, base + 0.30 * relevance_ratio), 4)


def _score_experience(years_exp: float) -> float:
    if jd.EXPERIENCE_IDEAL_MIN <= years_exp <= jd.EXPERIENCE_IDEAL_MAX:
        return 1.0
    if jd.EXPERIENCE_BAND_MIN <= years_exp <= jd.EXPERIENCE_BAND_MAX:
        return 0.85
    if years_exp < jd.EXPERIENCE_BAND_MIN:
        return round(max(0.0, 0.85 - (jd.EXPERIENCE_BAND_MIN - years_exp) * 0.15), 4)
    return round(max(0.3, 0.85 - (years_exp - jd.EXPERIENCE_BAND_MAX) * 0.05), 4)


def _score_location(features: dict) -> float:
    if not features["is_india"]:
        return 0.25 if features["willing_to_relocate"] else 0.15
    loc = features["location"]
    if loc in jd.LOCATION_PREFERRED:
        return 1.0
    if loc in jd.LOCATION_WELCOME:
        return 0.85
    return 0.70 if features["willing_to_relocate"] else 0.55


def _score_education(features: dict) -> float:
    score = 0.6
    if features["field_relevant"]:
        score += 0.2
    tier = features["best_education_tier"]
    if tier in ("tier_1", "tier_2"):
        score += 0.2
    elif tier == "tier_3":
        score += 0.1
    return round(min(1.0, score), 4)


def _behavioral_modifier(features: dict) -> float:
    days_inactive = features["days_since_active"]
    if days_inactive <= 30:
        activity = 1.0
    elif days_inactive >= 180:
        activity = 0.5
    else:
        activity = 1.0 - 0.5 * (days_inactive - 30) / 150

    response_rate = features["recruiter_response_rate"] or 0.0
    response = 0.7 + 0.3 * response_rate

    open_to_work = 1.05 if features["open_to_work_flag"] else 0.85

    interview_rate = features["interview_completion_rate"]
    interview = 0.85 + 0.15 * interview_rate if interview_rate is not None else 1.0

    modifier = 0.35 * activity + 0.35 * response + 0.15 * open_to_work + 0.15 * interview
    return round(max(0.4, min(1.15, modifier)), 4)


def score_candidate(features: dict, honeypot_score: float, is_honeypot: bool) -> ScoreResult:
    component_scores = {
        "skill": _score_skill(features),
        "title_career": _score_title_career(features),
        "experience": _score_experience(features["years_of_experience"]),
        "location": _score_location(features),
        "education": _score_education(features),
    }
    base_score = sum(WEIGHTS[k] * v for k, v in component_scores.items())

    disqualifiers_triggered = []
    multiplier = 1.0
    for flag, (penalty, _reason) in DISQUALIFIER_MULTIPLIERS.items():
        if features.get(flag):
            multiplier *= penalty
            disqualifiers_triggered.append(flag)

    behavioral_modifier = _behavioral_modifier(features)

    if is_honeypot:
        final_score = round(min(0.02, base_score * 0.02), 4)
    else:
        soft_honeypot_penalty = max(0.5, 1 - 0.15 * honeypot_score) if honeypot_score > 0 else 1.0
        final_score = round(
            max(0.0, min(1.0, base_score * multiplier * behavioral_modifier * soft_honeypot_penalty)), 4
        )

    return ScoreResult(
        final_score=final_score,
        base_score=round(base_score, 4),
        component_scores=component_scores,
        disqualifiers_triggered=disqualifiers_triggered,
        behavioral_modifier=behavioral_modifier,
        matched_required_skills={g: m.matched_keywords for g, m in features["required_matches"].items() if m.matched},
        matched_nice_skills={g: m.matched_keywords for g, m in features["nice_matches"].items() if m.matched},
        honeypot_score=honeypot_score,
        is_honeypot=is_honeypot,
    )
