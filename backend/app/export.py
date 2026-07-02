"""Excel export of a ranked candidate list.

Produces a formatted, recruiter-ready workbook: a summary sheet plus a
per-candidate scored/explained sheet, so the export is usable directly
without needing to open the app.
"""
import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.schemas import ParsedJD, RankedCandidate

HEADER_FILL = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
FLAG_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")

COLUMNS = [
    ("Rank", 6),
    ("Candidate ID", 12),
    ("Full Name", 20),
    ("Email", 26),
    ("Phone", 16),
    ("Location", 14),
    ("Current Title", 26),
    ("Experience (yrs)", 14),
    ("Education", 16),
    ("Education Field", 20),
    ("Skills", 45),
    ("Matched Required Skills", 35),
    ("Missing Required Skills", 35),
    ("Final Score", 12),
    ("Skill Match", 12),
    ("Experience Fit", 12),
    ("Education Fit", 12),
    ("Semantic Relevance", 14),
    ("Data Quality", 12),
    ("Quality Flags", 40),
    ("Expected CTC (Lakhs)", 16),
    ("Notice Period (days)", 16),
    ("Explanation", 80),
]


def _style_header(ws: Worksheet):
    for col_idx, (name, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.freeze_panes = "A2"


def _write_summary_sheet(wb: Workbook, jd: ParsedJD, total_considered: int, result_count: int):
    ws = wb.active
    ws.title = "Search Summary"
    rows = [
        ("Generated at", datetime.now().isoformat(timespec="seconds")),
        ("JD title", jd.title or "-"),
        ("Inferred domain", jd.inferred_domain or "-"),
        ("Seniority", jd.seniority or "-"),
        ("Location requirement", jd.location or "-"),
        ("Min experience (yrs)", jd.min_experience_years if jd.min_experience_years is not None else "-"),
        ("Max experience (yrs)", jd.max_experience_years if jd.max_experience_years is not None else "-"),
        ("Min education level", jd.min_education_level or "-"),
        ("Required skills", ", ".join(jd.required_skills) or "-"),
        ("Nice-to-have skills", ", ".join(jd.nice_to_have_skills) or "-"),
        ("Candidates considered", total_considered),
        ("Candidates returned", result_count),
    ]
    ws.cell(row=1, column=1, value="Field").font = HEADER_FONT
    ws.cell(row=1, column=1).fill = HEADER_FILL
    ws.cell(row=1, column=2, value="Value").font = HEADER_FONT
    ws.cell(row=1, column=2).fill = HEADER_FILL
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 90
    for r, (k, v) in enumerate(rows, start=2):
        ws.cell(row=r, column=1, value=k)
        ws.cell(row=r, column=2, value=str(v))


def build_ranked_excel(jd: ParsedJD, results: list[RankedCandidate], total_considered: int) -> bytes:
    wb = Workbook()
    _write_summary_sheet(wb, jd, total_considered, len(results))

    ws = wb.create_sheet("Ranked Candidates")
    _style_header(ws)

    for i, c in enumerate(results, start=1):
        has_critical_flag = any(f.severity == "critical" for f in c.quality_flags)
        row_values = [
            i, c.candidate_id, c.full_name, c.email, c.phone, c.location,
            c.current_title, c.total_experience_years, c.education_level,
            c.education_field, ", ".join(c.skills),
            ", ".join(c.skill_detail.matched_required),
            ", ".join(c.skill_detail.missing_required),
            c.score.final_score, c.score.skill_match, c.score.experience_fit,
            c.score.education_fit, c.score.semantic_relevance, c.score.data_quality,
            "; ".join(f"[{f.severity}] {f.message}" for f in c.quality_flags),
            c.expected_ctc_lakhs, c.notice_period_days,
            " | ".join(c.explanation),
        ]
        row_idx = i + 1
        for col_idx, value in enumerate(row_values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=col_idx in (11, 12, 13, 20, 23))
            if has_critical_flag:
                cell.fill = FLAG_FILL

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
