"""FastAPI app for the Polynomial Factorization Tutor.

Endpoints:
    GET  /          Tiny interactive demo page (static HTML).
    GET  /health    Liveness check.
    POST /factor    Factor a polynomial.
    POST /diagnose  Diagnose a student factorization attempt.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from polynomial_tutor.core import diagnose, factor_polynomial

app = FastAPI(
    title="Polynomial Factorization Tutor",
    description=(
        "Factor polynomials with SymPy and diagnose common factorization "
        "misconceptions with a Socratic hint, not just the answer."
    ),
    version="0.1.0",
)

_STATIC_DIR = Path(__file__).parent / "static"


class FactorRequest(BaseModel):
    expression: str = Field(..., examples=["x^2 - 5x + 6"])


class FactorResponse(BaseModel):
    original: str
    expanded: str
    factored: str
    factors: list[str]
    degree: int
    is_fully_factored: bool


class DiagnoseRequest(BaseModel):
    problem: str = Field(..., examples=["x^2 - 5x + 6"])
    attempt: str = Field(..., examples=["(x+2)(x+3)"])


class DiagnoseResponse(BaseModel):
    is_correct: bool
    misconception: str | None
    misconception_label: str | None
    explanation: str
    hint: str
    correct_factorization: str
    student_expanded: str
    problem_expanded: str


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(_STATIC_DIR / "index.html", media_type="text/html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/factor", response_model=FactorResponse)
def factor_endpoint(payload: FactorRequest) -> FactorResponse:
    try:
        result = factor_polynomial(payload.expression)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FactorResponse(**result.__dict__)


@app.post("/diagnose", response_model=DiagnoseResponse)
def diagnose_endpoint(payload: DiagnoseRequest) -> DiagnoseResponse:
    try:
        result = diagnose(payload.problem, payload.attempt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return DiagnoseResponse(**result.__dict__)
