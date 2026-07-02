import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import io

from app.data_store import get_store
from app.export import build_ranked_excel
from app.jd_parser import parse_jd
from app.ranking import rank_candidates
from app.sample_jds import SAMPLE_JDS
from app.schemas import JDParseRequest, ParsedJD, RankRequest, RankResponse

app = FastAPI(title="Intelligent Candidate Discovery Portal", version="1.0.0")

default_origins = [
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://localhost:3000", "http://127.0.0.1:3000",
]
extra_origin = os.environ.get("FRONTEND_ORIGIN")
allow_origins = default_origins + ([extra_origin] if extra_origin else [])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _warm_cache():
    get_store()  # load + index candidate pool eagerly so first request is fast


@app.get("/api/health")
def health():
    store = get_store()
    return {"status": "ok", "candidate_count": store.size()}


@app.get("/api/sample-jds")
def sample_jds():
    return SAMPLE_JDS


@app.get("/api/meta")
def meta():
    store = get_store()
    df = store.df
    return {
        "total_candidates": len(df),
        "locations": sorted(df["location"].dropna().unique().tolist()),
        "domains": sorted(df["domain"].dropna().unique().tolist()),
        "education_levels": sorted(df["education_level"].dropna().unique().tolist()),
    }


@app.post("/api/jd/parse", response_model=ParsedJD)
def parse_jd_endpoint(payload: JDParseRequest):
    return parse_jd(payload.jd_text)


@app.post("/api/rank", response_model=RankResponse)
def rank_endpoint(payload: RankRequest):
    store = get_store()
    results, total_considered = rank_candidates(
        store=store,
        jd=payload.parsed_jd,
        weights=payload.weights,
        top_n=payload.top_n,
        location_filter=payload.location_filter,
        min_experience_filter=payload.min_experience_filter,
    )
    return RankResponse(
        parsed_jd=payload.parsed_jd,
        total_candidates_considered=total_considered,
        results=results,
    )


@app.post("/api/export")
def export_endpoint(payload: RankRequest):
    store = get_store()
    results, total_considered = rank_candidates(
        store=store,
        jd=payload.parsed_jd,
        weights=payload.weights,
        top_n=payload.top_n,
        location_filter=payload.location_filter,
        min_experience_filter=payload.min_experience_filter,
    )
    if not results:
        raise HTTPException(status_code=404, detail="No candidates matched the given criteria.")

    xlsx_bytes = build_ranked_excel(payload.parsed_jd, results, total_considered)
    filename = f"ranked_candidates_{(payload.parsed_jd.title or 'jd').strip().replace(' ', '_')[:40]}.xlsx"
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
