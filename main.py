from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, constr

from checker import ClaimResult, check_answer, find_missing_facts

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Grounded or Not",
    summary="A reference-grounding checker for AI answers.",
    description=(
        "Break an answer into claims, compare each claim with policy text, "
        "show matching evidence, and optionally flag required facts that were omitted. "
        "This service uses a transparent deterministic lexical baseline."
    ),
    version="1.0.0",
)


class CheckRequest(BaseModel):
    reference: constr(strip_whitespace=True, min_length=1, max_length=50000) = Field(
        description="Policy or reference text (up to 50,000 characters)."
    )
    answer: constr(strip_whitespace=True, min_length=1, max_length=10000) = Field(
        description="AI answer to check (up to 10,000 characters)."
    )
    required_facts: list[constr(strip_whitespace=True, min_length=1, max_length=500)] = Field(
        default_factory=list,
        description="Optional facts the answer should include; provide one fact per item.",
        max_length=30,
    )


class ClaimResponse(BaseModel):
    claim: str
    verdict: str
    evidence: list[str]
    coverage: float = Field(ge=0, le=1, description="Fraction of claim terms matched in one reference sentence.")
    explanation: str


class CheckResponse(BaseModel):
    overall_verdict: str
    claims: list[ClaimResponse]
    claim_count: int
    missing_required_facts: list[str]


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/check", response_model=CheckResponse, tags=["grounding"])
def check(request: CheckRequest) -> CheckResponse:
    results: list[ClaimResult] = check_answer(request.reference, request.answer)
    claims = [ClaimResponse(**result.to_dict()) for result in results]
    verdicts = {claim.verdict for claim in claims}
    if "contradicted" in verdicts:
        overall = "contradicted"
    elif "unsupported" in verdicts:
        overall = "unsupported"
    elif "off_topic" in verdicts:
        overall = "off_topic"
    elif "partially_supported" in verdicts:
        overall = "partially_supported"
    else:
        overall = "supported"

    return CheckResponse(
        overall_verdict=overall,
        claims=claims,
        claim_count=len(claims),
        missing_required_facts=find_missing_facts(request.required_facts, request.answer),
    )


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
