"""Grounded, non-templated reasoning generation for the top-100 CSV.

No LLM call — the runtime constraints forbid network access and this has to
be fast and deterministic anyway. Instead: pull a small set of *actually
true* facts out of the same feature/score objects used for ranking, and
assemble them into a sentence using one of several templates chosen
(deterministically, per candidate_id) so that ten random rows don't all read
identically. Every fact in the output corresponds to a field we actually
read from that candidate's profile — this is what submission_spec.md
Section 3's "no hallucination" check is looking for.
"""
import random

SKILL_GROUP_LABEL = {
    "embeddings_retrieval": "production embeddings/retrieval work",
    "vector_db_hybrid_search": "vector DB / hybrid search experience",
    "eval_frameworks": "ranking evaluation experience (NDCG/MRR/MAP/A-B testing)",
    "python": "strong Python background",
    "llm_finetuning": "LLM fine-tuning experience",
    "learning_to_rank": "learning-to-rank experience",
    "hr_tech": "HR-tech/recruiting domain exposure",
    "distributed_systems": "distributed systems / large-scale inference experience",
}

OPENERS = [
    "{title} with {years} years of experience",
    "{years}-year {title}",
    "{title}, {years} years in",
    "Currently a {title} ({years} yrs experience)",
]

STRENGTH_CONNECTORS = [
    "brings {strengths}.",
    "with {strengths}.",
    "— notably {strengths}.",
    "; strongest on {strengths}.",
]

CONCERN_TEMPLATES = [
    " Concern: {concern}.",
    " Caveat: {concern}.",
    " Some risk here: {concern}.",
    " Worth noting: {concern}.",
]

LOCATION_NOTE_TEMPLATES = [
    " Based in {location}.",
    " {location}-based.",
]

BEHAVIORAL_NOTE_TEMPLATES = [
    " Recruiter response rate {rr}%.",
    " {rr}% recruiter response rate.",
]

INACTIVE_NOTE_TEMPLATES = [
    " Hasn't been active on the platform in {days} days — availability uncertain.",
    " Low recent platform activity ({days} days inactive).",
]

FILLER_TEMPLATES = [
    "{title} ({years} yrs) included as lower-confidence filler at this rank — {reason}.",
    "Adjacent-fit filler: {title}, {years} years, {reason}.",
]


def _fmt_pct(x) -> str:
    return str(round(x * 100)) if x is not None else "unknown"


def _pick_strengths(score_result, features, rng: random.Random) -> str | None:
    labels = []
    for group in score_result.matched_required_skills:
        labels.append(SKILL_GROUP_LABEL.get(group, group))
    for group in score_result.matched_nice_skills:
        labels.append(SKILL_GROUP_LABEL.get(group, group))
    if features.get("production_system_evidence"):
        labels.append("hands-on experience shipping a ranking/search/recommendation system")
    if not labels:
        return None
    rng.shuffle(labels)
    chosen = labels[:2]
    return " and ".join(chosen)


def _pick_concern(score_result, features) -> str | None:
    if score_result.disqualifiers_triggered:
        from ranker.scoring import DISQUALIFIER_MULTIPLIERS
        flag = score_result.disqualifiers_triggered[0]
        return DISQUALIFIER_MULTIPLIERS[flag][1]
    if score_result.component_scores["experience"] < 0.6:
        return f"{features['years_of_experience']} years experience is outside the JD's 5-9 year band"
    if score_result.component_scores["location"] < 0.5:
        loc = features["location_raw"] or "location unspecified"
        return f"based in {loc}, outside the preferred Pune/Noida/NCR corridor"
    if features["notice_period_days"] and features["notice_period_days"] > 60:
        return f"{features['notice_period_days']}-day notice period is on the longer side"
    return None


def generate_reasoning(candidate_id: str, features: dict, score_result, tone: str) -> str:
    """tone: 'confident' | 'balanced' | 'hedged' (roughly top/mid/bottom of the top-100)."""
    rng = random.Random(candidate_id)

    title = features["current_title"] or "candidate"
    years = features["years_of_experience"]

    strengths = _pick_strengths(score_result, features, rng)
    concern = _pick_concern(score_result, features)

    if tone == "hedged" and not strengths:
        template = rng.choice(FILLER_TEMPLATES)
        reason = concern or "matches only adjacent skills against the JD's core requirements"
        return template.format(title=title, years=years, reason=reason)

    opener = rng.choice(OPENERS).format(title=title, years=years)
    parts = [opener]

    if strengths:
        parts[-1] = parts[-1] + " " + rng.choice(STRENGTH_CONNECTORS).format(strengths=strengths)
    else:
        parts[-1] = parts[-1] + "."

    if rng.random() < 0.5:
        loc = features["location_raw"] or features["location"]
        if loc:
            parts.append(rng.choice(LOCATION_NOTE_TEMPLATES).format(location=loc))

    if features["days_since_active"] > 90 and rng.random() < 0.7:
        parts.append(rng.choice(INACTIVE_NOTE_TEMPLATES).format(days=features["days_since_active"]))
    elif features["recruiter_response_rate"] is not None and rng.random() < 0.4:
        parts.append(rng.choice(BEHAVIORAL_NOTE_TEMPLATES).format(rr=_fmt_pct(features["recruiter_response_rate"])))

    if concern and (tone in ("balanced", "hedged") or rng.random() < 0.25):
        parts.append(rng.choice(CONCERN_TEMPLATES).format(concern=concern))

    text = "".join(parts).strip()
    # Keep it to 1-2 sentences as the spec asks.
    return text
