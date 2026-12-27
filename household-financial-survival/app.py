"""Web server: a stateless JSON API and the built React interface.

Nothing a user sends is stored or logged: each request is calculated in memory
and forgotten. Run with `uvicorn app:app --no-access-log`.
"""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

import service
from core.models import HORIZON_MONTHS, ShockParams
from reports.excel import build_excel
from reports.pdf import build_pdf
from shared.i18n import LANGUAGES, T

WEB = Path(__file__).parent / "web"
MAX_BODY = 200_000  # bytes
MONEY = Field(0, ge=0, le=1e15, allow_inf_nan=False)
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

log = logging.getLogger("household")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExpenseIn(Strict):
    name: str = Field(max_length=100)
    amount: float = MONEY
    essential: bool = True


class LoanIn(Strict):
    name: str = Field("", max_length=100)
    balance: float = MONEY
    annual_rate: float = Field(0, ge=0, le=500, allow_inf_nan=False)
    monthly_payment: float = MONEY
    remaining_months: int = Field(12, ge=0, le=600)
    original_amount: float | None = Field(None, ge=0, le=1e15, allow_inf_nan=False)
    next_payment_date: date | None = None
    prepayment_fee_pct: float = Field(0, ge=0, le=100, allow_inf_nan=False)
    prepayment_fee_fixed: float = MONEY
    confirmed: bool = False


class HouseholdIn(Strict):
    members: int = Field(1, ge=1, le=50)
    main_income: float = MONEY
    additional_income: float = MONEY
    other_income: float = MONEY
    irregular_income: float = MONEY
    include_irregular: bool = False
    expenses: list[ExpenseIn] = Field(default_factory=list, max_length=100)
    available_savings: float = MONEY
    protected_savings: float = MONEY
    loans: list[LoanIn] = Field(default_factory=list, max_length=20)
    reserve_months: float = Field(3, ge=1, le=36, allow_inf_nan=False)


class ShockIn(Strict):
    income_drop_pct: float = Field(20, ge=0, le=100, allow_inf_nan=False)
    income_drop_months: int = Field(2, ge=0, le=HORIZON_MONTHS)
    expense_increase_pct: float = Field(10, ge=0, le=100, allow_inf_nan=False)
    expense_start_month: int = Field(1, ge=1, le=HORIZON_MONTHS)
    expense_duration_months: int = Field(12, ge=1, le=HORIZON_MONTHS)


class Payload(Strict):
    household: HouseholdIn
    shock: ShockIn = Field(default_factory=ShockIn)
    cash_buffer: float | None = Field(None, ge=0, le=1e15, allow_inf_nan=False)
    lang: Literal["en", "ru", "uz"] = "en"


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or int(length) > MAX_BODY:
            return JSONResponse({"error": "too_large"}, status_code=413)
    try:
        response = await call_next(request)
    except Exception as error:  # messages and tracebacks may contain user data
        log.error("%s failed: %s", request.url.path, type(error).__name__)
        response = JSONResponse({"error": "failed"}, status_code=500)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, error: RequestValidationError):
    """Name the fields that failed, never echo their values."""
    fields = [".".join(str(p) for p in e["loc"][1:]) for e in error.errors()]
    return JSONResponse({"error": "invalid", "fields": fields}, status_code=422)


@app.get("/healthz")
def healthz():
    return PlainTextResponse("ok")


@app.get("/api/texts")
def texts():
    return {"languages": LANGUAGES,
            "texts": {lang: {k: v[i] for k, v in T.items()}
                      for i, lang in enumerate(LANGUAGES)}}


def _inputs(p: Payload):
    h = service.to_household(p.household)
    shock = ShockParams(**p.shock.model_dump())
    buffer = (service.totals(h)["default_buffer"]
              if p.cash_buffer is None else p.cash_buffer)
    return h, shock, buffer, [l.confirmed for l in p.household.loans]


@app.post("/api/analyze")
def analyze(p: Payload):
    h, shock, buffer, confirmed = _inputs(p)
    return service.analyze(h, shock, buffer, confirmed, p.lang)


@app.post("/api/export/{kind}")
def export(kind: Literal["xlsx", "pdf"], p: Payload):
    h, shock, buffer, confirmed = _inputs(p)
    tr = service.translator(p.lang)
    _, blocked = service.loan_reports(h, confirmed, tr)
    if blocked:
        return JSONResponse({"error": "blocked"}, status_code=409)
    build, media = ((build_excel, XLSX) if kind == "xlsx"
                    else (build_pdf, "application/pdf"))
    content = build(h, shock, buffer, tr, {"members": p.household.members})
    return Response(content, media_type=media, headers={
        "Content-Disposition":
            f'attachment; filename="household_financial_survival.{kind}"'})


if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
