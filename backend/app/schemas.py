from typing import Optional

from pydantic import BaseModel, Field


class JDParseRequest(BaseModel):
    jd_text: str = Field(..., min_length=20, description="Raw job description text")


class ParsedJD(BaseModel):
    title: Optional[str] = None
    inferred_domain: Optional[str] = None
    seniority: Optional[str] = None
    required_skills: list[str] = []
    nice_to_have_skills: list[str] = []
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    min_education_level: Optional[str] = None
    location: Optional[str] = None
    raw_text: str = ""


class RankWeights(BaseModel):
    skill_match: float = 0.45
    experience_fit: float = 0.20
    education_fit: float = 0.10
    semantic_relevance: float = 0.15
    data_quality: float = 0.10


class RankRequest(BaseModel):
    parsed_jd: ParsedJD
    weights: Optional[RankWeights] = None
    top_n: int = 25
    location_filter: Optional[str] = None
    min_experience_filter: Optional[float] = None


class SkillMatchDetail(BaseModel):
    matched_required: list[str] = []
    missing_required: list[str] = []
    matched_nice_to_have: list[str] = []
    extra_skills: list[str] = []


class ScoreBreakdown(BaseModel):
    skill_match: float
    experience_fit: float
    education_fit: float
    semantic_relevance: float
    data_quality: float
    final_score: float


class QualityFlag(BaseModel):
    code: str
    message: str
    severity: str  # "info" | "warning" | "critical"


class RankedCandidate(BaseModel):
    candidate_id: str
    full_name: str
    email: str
    phone: str
    location: str
    current_title: str
    total_experience_years: Optional[float]
    education_level: Optional[str]
    education_field: Optional[str]
    skills: list[str]
    past_companies: str
    summary: str
    expected_ctc_lakhs: Optional[float]
    notice_period_days: Optional[int]
    score: ScoreBreakdown
    skill_detail: SkillMatchDetail
    quality_flags: list[QualityFlag]
    explanation: list[str]


class RankResponse(BaseModel):
    parsed_jd: ParsedJD
    total_candidates_considered: int
    results: list[RankedCandidate]
