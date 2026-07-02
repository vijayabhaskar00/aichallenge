"""Generates a realistic synthetic candidate dataset for the demo.

Run standalone: `python -m app.generate_data`
Produces backend/app/data/candidates.csv

This is a stand-in for a real resume/ATS export. It intentionally injects a
small percentage of "messy" profiles (missing fields, skill-stuffed,
experience/age inconsistencies, near-duplicate resumes) so the data
validation layer in ranking.py has real signal to detect.
"""
import csv
import random
from pathlib import Path

from faker import Faker

from app.skills_taxonomy import (
    DOMAIN_TITLES,
    EDUCATION_FIELDS,
    EDUCATION_LEVELS,
    INDIAN_CITIES,
    SKILL_DOMAINS,
)

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

N_CANDIDATES = 600
OUT_PATH = Path(__file__).parent / "data" / "candidates.csv"

SUMMARY_TEMPLATES = [
    "{title} with {years} years of experience in {domain_label}, skilled in "
    "{skill_a}, {skill_b} and {skill_c}. Previously worked at {company}, "
    "focused on {focus}.",
    "{years}+ year {domain_label} professional currently working as {title} "
    "at {company}. Strong hands-on experience with {skill_a} and {skill_b}, "
    "with a track record of {focus}.",
    "{title} at {company} with expertise in {skill_a}, {skill_b}, {skill_c}. "
    "{years} years building {focus} in the {domain_label} space.",
]

FOCUS_PHRASES = [
    "scalable systems", "cross-functional product delivery", "data-driven decision making",
    "customer-facing platforms", "process automation", "high-growth startup environments",
    "enterprise-grade solutions", "user-centric design", "revenue growth initiatives",
    "cloud-native infrastructure",
]


def pick_skills(domain: str, k: int) -> list[str]:
    pool = SKILL_DOMAINS[domain]
    k = min(k, len(pool))
    return random.sample(pool, k)


def build_summary(title, years, domain_label, skills, company):
    template = random.choice(SUMMARY_TEMPLATES)
    a, b, c = (skills + skills)[:3]
    return template.format(
        title=title, years=years, domain_label=domain_label.replace("_", " "),
        skill_a=a, skill_b=b, skill_c=c, company=company,
        focus=random.choice(FOCUS_PHRASES),
    )


def make_candidate(cid: int) -> dict:
    domain = random.choice(list(SKILL_DOMAINS.keys()))
    title = random.choice(DOMAIN_TITLES[domain])
    years_exp = round(random.uniform(0.5, 18), 1)
    age = max(21, int(years_exp + random.randint(21, 26)))
    education_level = random.choices(EDUCATION_LEVELS, weights=[10, 55, 30, 5])[0]
    education_field = random.choice(EDUCATION_FIELDS)
    n_skills = random.randint(4, 9)
    skills = pick_skills(domain, n_skills)
    company = fake.company()
    city = random.choice(INDIAN_CITIES)
    summary = build_summary(title, years_exp, domain, skills, company)

    return {
        "candidate_id": f"C{cid:05d}",
        "full_name": fake.name(),
        "email": fake.unique.email(),
        "phone": fake.phone_number(),
        "location": city,
        "current_title": title,
        "domain": domain,
        "total_experience_years": years_exp,
        "age": age,
        "education_level": education_level,
        "education_field": education_field,
        "skills": ", ".join(skills),
        "past_companies": f"{company}; {fake.company()}",
        "summary": summary,
        "resume_last_updated": fake.date_between(start_date="-2y", end_date="today").isoformat(),
        "expected_ctc_lakhs": round(random.uniform(4, 60), 1),
        "notice_period_days": random.choice([0, 15, 30, 45, 60, 90]),
    }


def inject_data_quality_issues(rows: list[dict]) -> None:
    """Mutates a subset of rows in place to simulate real-world messy data."""
    n = len(rows)

    # Missing critical fields
    for r in random.sample(rows, k=max(1, n // 40)):
        r["skills"] = ""

    for r in random.sample(rows, k=max(1, n // 50)):
        r["total_experience_years"] = ""

    # Keyword-stuffed profiles (suspiciously many skills, likely padded)
    for r in random.sample(rows, k=max(1, n // 35)):
        domain = r["domain"]
        all_domain_skills = SKILL_DOMAINS[domain]
        extra = random.sample(
            [s for skills in SKILL_DOMAINS.values() for s in skills], k=25
        )
        r["skills"] = ", ".join(sorted(set(all_domain_skills + extra)))

    # Age / experience inconsistency (implausible: experience >= age - 15)
    for r in random.sample(rows, k=max(1, n // 60)):
        try:
            years = float(r["total_experience_years"])
            r["age"] = max(18, int(years + random.randint(1, 4)))
        except (ValueError, TypeError):
            pass

    # Near-duplicate resumes (copy-pasted profiles, different names/ids)
    dup_sources = random.sample(rows, k=max(1, n // 45))
    for src in dup_sources:
        clone = dict(src)
        clone["candidate_id"] = f"C{random.randint(90000, 99999)}"
        clone["full_name"] = fake.name()
        clone["email"] = fake.unique.email()
        clone["phone"] = fake.phone_number()
        rows.append(clone)


def main():
    rows = [make_candidate(i) for i in range(1, N_CANDIDATES + 1)]
    inject_data_quality_issues(rows)
    random.shuffle(rows)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} candidates to {OUT_PATH}")


if __name__ == "__main__":
    main()
