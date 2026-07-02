"""Structured encoding of job_description.md (Senior AI Engineer, Redrob AI).

Every list/threshold here traces back to a specific sentence in
spec/job_description.md. Keeping the JD as data (not hard-coded scoring
logic) makes the mapping from "what the JD says" to "what the scorer checks"
auditable — which matters given Stage 4/5 of the evaluation explicitly review
methodology coherence and ask us to defend design choices.
"""

# --- "Things you absolutely need" -------------------------------------------------
REQUIRED_SKILL_GROUPS: dict[str, list[str]] = {
    "embeddings_retrieval": [
        "sentence-transformers", "sentence transformers", "sentencetransformers",
        "openai embeddings", "bge", "e5", "dense retrieval", "embedding model",
        "embeddings-based retrieval", "semantic search", "vector search",
        "text embeddings", "embedding drift", "embedding pipeline",
    ],
    "vector_db_hybrid_search": [
        "pinecone", "weaviate", "qdrant", "milvus", "faiss",
        "vector database", "vector db", "hybrid search", "hybrid retrieval",
        "ann search", "approximate nearest neighbor",
    ],
    "python": ["python"],
    "eval_frameworks": [
        "ndcg", "mrr", "map", "mean average precision", "mean reciprocal rank",
        "a/b test", "a/b testing", "ab testing", "offline evaluation",
        "online evaluation", "offline-to-online", "precision@k", "recall@k",
        "evaluation framework", "ranking evaluation", "click-through rate",
        "ctr", "relevance evaluation",
    ],
}

# Ambiguous keywords that are strong ML-retrieval signals in context but are
# just as commonly used for plain log/text search with no ML involved
# (e.g. "Elasticsearch for our log pipeline"). Only credited toward
# vector_db_hybrid_search if a retrieval-context keyword also appears
# somewhere in the same candidate's text — see features.py.
AMBIGUOUS_SEARCH_KEYWORDS = ["opensearch", "elasticsearch"]
RETRIEVAL_CONTEXT_KEYWORDS = [
    "embedding", "semantic search", "vector", "similarity search", "reranking",
    "re-ranking", "retrieval", "dense retrieval", "hybrid search", "knn search",
]

# --- "Things we'd like you to have but won't reject you for" ----------------------
NICE_TO_HAVE_SKILL_GROUPS: dict[str, list[str]] = {
    "llm_finetuning": ["lora", "qlora", "peft", "fine-tuning", "finetuning", "fine-tune", "instruction tuning"],
    "learning_to_rank": [
        "learning to rank", "learning-to-rank", "ltr", "lambdamart",
        "xgboost", "ranknet", "gradient boosted", "neural ranking",
    ],
    "hr_tech": [
        "hr tech", "hr-tech", "recruiting", "recruitment", "talent acquisition",
        "marketplace", "ats", "applicant tracking",
    ],
    "distributed_systems": [
        "distributed systems", "large-scale inference", "distributed training",
        "model serving", "inference optimization", "sharding", "high-throughput inference",
    ],
}

# Evidence a candidate has actually shipped the kind of system the JD cares about,
# not just studied it.
PRODUCTION_SYSTEM_KEYWORDS = [
    "recommendation system", "recommender system", "recommender", "search ranking",
    "ranking system", "retrieval system", "matching system", "search infrastructure",
    "personalization", "relevance ranking", "candidate matching", "job matching",
    "search relevance", "query understanding",
]

DEPLOYMENT_EVIDENCE_KEYWORDS = [
    "production", "deployed", "shipped", "scale", "real users", "live traffic",
    "at scale", "millions of", "rolled out", "launched",
]

# --- "Title-relevant" roles used for the title/career component -------------------
ML_AI_TITLE_KEYWORDS = [
    "machine learning engineer", "ml engineer", "ai engineer", "applied scientist",
    "search engineer", "ranking engineer", "data scientist", "research engineer",
    "recommendation", "information retrieval", "nlp engineer", "applied ml",
    "applied ai", "senior ai engineer", "staff ai engineer",
]

NON_FIT_TITLE_KEYWORDS = [
    "marketing manager", "sales executive", "account manager", "hr manager",
    "content writer", "graphic designer", "business analyst", "accountant",
    "operations manager", "customer support", "project manager", "mechanical engineer",
    "civil engineer",
]

# --- "Things we explicitly do NOT want" (soft disqualifiers, multiplicative) -------
CONSULTING_FIRMS = {
    "tcs", "tata consultancy services", "infosys", "wipro", "accenture",
    "cognizant", "capgemini", "hcl", "hcltech", "hcl technologies",
    "tech mahindra", "lti", "ltimindtree", "l&t infotech", "mindtree",
    "mphasis", "hexaware", "persistent systems", "genpact", "wns", "ibm services",
}

CV_SPEECH_ROBOTICS_KEYWORDS = [
    "computer vision", "speech recognition", "robotics", "autonomous vehicle",
    "slam", "asr", "text-to-speech", "text to speech", "tts", "object detection",
    "image segmentation", "lidar", "motion planning",
]
NLP_IR_KEYWORDS = [
    "nlp", "natural language processing", "information retrieval", "search",
    "ranking", "embeddings", "language model", "text classification",
    "retrieval", "semantic",
]

RESEARCH_ONLY_KEYWORDS = [
    "research scientist", "postdoctoral", "postdoc", "research fellow",
    "phd candidate", "research intern", "academic researcher",
]

NO_CODE_LEADERSHIP_TITLE_KEYWORDS = [
    "engineering manager", "director", "vp ", "vp,", "vice president",
    "head of", "architect", "tech lead", "technical lead",
]

RECENT_LLM_WRAPPER_SKILLS = ["langchain", "openai api", "gpt wrapper", "llamaindex"]
PRE_LLM_ML_EVIDENCE_KEYWORDS = [
    "machine learning", "recommendation", "search", "ranking", "retrieval",
    "embeddings", "nlp", "classifier", "regression model", "feature engineering",
]

OSS_EXTERNAL_VALIDATION_KEYWORDS = [
    "open source", "open-source", "github", "published", "paper", "conference",
    "blog post", "talk at", "presented at", "arxiv",
]

TITLE_SENIORITY_LADDER = ["engineer", "senior", "staff", "principal", "lead"]

# --- Location (Section "On location, comp, and logistics") ------------------------
LOCATION_PREFERRED = {"pune", "noida"}
LOCATION_WELCOME = {
    "hyderabad", "mumbai", "delhi", "new delhi", "delhi ncr", "gurugram",
    "gurgaon", "ghaziabad", "faridabad",
}

# --- Experience band ----------------------------------------------------------------
EXPERIENCE_IDEAL_MIN = 6.0
EXPERIENCE_IDEAL_MAX = 8.0
EXPERIENCE_BAND_MIN = 5.0
EXPERIENCE_BAND_MAX = 9.0

# --- Notice period (Section "On location, comp, and logistics") -------------------
NOTICE_PERIOD_IDEAL_DAYS = 30
NOTICE_PERIOD_BUYOUT_DAYS = 30
