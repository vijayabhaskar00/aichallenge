"""Implausible-profile ("honeypot") detection.

The dataset intentionally contains ~80 candidates with subtly impossible
profiles (spec/submission_spec.md Section 7). We don't have a labeled list —
detection has to come from internal consistency checks on fields the schema
actually gives us: does the stated experience match the career history math,
do "expert" skills have any time behind them, do jobs overlap impossibly,
does the education timeline make sense.

Each check contributes points to an implausibility score. We require *two*
corroborating signals (or one extreme signal) before hard-flagging a
candidate as a honeypot, to keep false positives low — a wrongly-excluded
strong candidate costs NDCG just as much as a wrongly-included honeypot
costs the honeypot-rate gate.
"""
from dataclasses import dataclass, field

HONEYPOT_HARD_THRESHOLD = 3  # points; see weights below
EXPERT_SKILL_ZERO_DURATION_MONTHS = 6
SEVERE_EXPERIENCE_OVERAGE_RATIO = 1.5
LARGE_OVERLAP_MONTHS = 12
SMALL_OVERLAP_SLACK_MONTHS = 2
LONG_TENURE_SMALL_COMPANY_MONTHS = 180


@dataclass
class HoneypotAssessment:
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)
    is_honeypot: bool = False


def _parse_year(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        return int(date_str[:4])
    except (ValueError, TypeError):
        return None


def assess_honeypot(candidate: dict) -> HoneypotAssessment:
    a = HoneypotAssessment()
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", []) or []
    education = candidate.get("education", []) or []
    skills = candidate.get("skills", []) or []

    years_exp = profile.get("years_of_experience")

    # 1. Career-history months vs. stated years_of_experience.
    if years_exp is not None and career:
        total_months = sum(j.get("duration_months") or 0 for j in career)
        expected_months = years_exp * 12
        if expected_months > 0 and total_months > expected_months * SEVERE_EXPERIENCE_OVERAGE_RATIO + 6:
            a.score += 2
            a.reasons.append(
                f"career history sums to {total_months} months but only "
                f"{years_exp} years ({expected_months:.0f} months) of experience claimed"
            )

    # 2. "Expert"/"advanced" skills with ~zero time behind them.
    zero_duration_expert_skills = [
        s.get("name") for s in skills
        if s.get("proficiency") in ("expert", "advanced")
        and (s.get("duration_months") or 0) < EXPERT_SKILL_ZERO_DURATION_MONTHS
    ]
    if len(zero_duration_expert_skills) >= 3:
        a.score += 2
        a.reasons.append(
            f"{len(zero_duration_expert_skills)} skills listed as expert/advanced "
            f"with under {EXPERT_SKILL_ZERO_DURATION_MONTHS} months of use"
        )
    elif len(zero_duration_expert_skills) >= 1:
        a.score += 0.5

    # 3. Overlapping jobs beyond a normal transition-notice-period slack.
    dated_jobs = [
        (j.get("start_date"), j.get("end_date") or "9999-12-31")
        for j in career if j.get("start_date")
    ]
    dated_jobs.sort()
    overlap_flags = 0
    max_overlap_months = 0
    for i in range(len(dated_jobs) - 1):
        _, end_i = dated_jobs[i]
        start_next, _ = dated_jobs[i + 1]
        try:
            end_y, end_m = int(end_i[:4]), int(end_i[5:7])
            start_y, start_m = int(start_next[:4]), int(start_next[5:7])
            overlap_months = (end_y - start_y) * 12 + (end_m - start_m)
        except (ValueError, TypeError):
            continue
        if overlap_months > SMALL_OVERLAP_SLACK_MONTHS:
            overlap_flags += 1
            max_overlap_months = max(max_overlap_months, overlap_months)
    if max_overlap_months > LARGE_OVERLAP_MONTHS:
        a.score += 2
        a.reasons.append(f"career history has a {max_overlap_months}-month overlap between two jobs")
    elif overlap_flags >= 2:
        a.score += 1
        a.reasons.append(f"career history has {overlap_flags} overlapping job periods")

    # 4. Education timeline inconsistency.
    for e in education:
        sy, ey = e.get("start_year"), e.get("end_year")
        if sy and ey and ey < sy:
            a.score += 2
            a.reasons.append(f"education end_year {ey} precedes start_year {sy}")

    grad_years = [e.get("end_year") for e in education if e.get("end_year")]
    if grad_years and dated_jobs:
        latest_grad = max(grad_years)
        first_job_year = _parse_year(dated_jobs[0][0])
        if first_job_year and first_job_year < latest_grad - 1:
            a.score += 1
            a.reasons.append(
                f"career starts ({first_job_year}) more than a year before stated graduation ({latest_grad})"
            )

    # 5. Weak signal: implausibly long single tenure at a consistently tiny company.
    for j in career:
        if (j.get("duration_months") or 0) > LONG_TENURE_SMALL_COMPANY_MONTHS and j.get("company_size") in ("1-10", "11-50"):
            a.score += 0.5
            a.reasons.append(
                f"{j.get('duration_months')} months at a {j.get('company_size')}-employee company"
            )

    a.is_honeypot = a.score >= HONEYPOT_HARD_THRESHOLD
    return a
