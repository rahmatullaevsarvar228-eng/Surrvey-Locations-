"""The web API: reference figures, validation, exports and privacy."""
import logging
import sys
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

import app as server
from reports.excel import SHEETS
from shared.i18n import T

client = TestClient(server.app)
LOAN = {"balance": 12_000_000, "annual_rate": 24, "monthly_payment": 1_134_716,
        "remaining_months": 12}


def body(lang="en", **household):
    base = {"main_income": 10_000_000, "available_savings": 20_000_000,
            "expenses": [{"name": "Food", "amount": 8_000_000}]}
    return {"household": {**base, **household}, "lang": lang}


def analyze(payload):
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def cash_ends(answer):
    return [s["summary"]["cash_end"] for s in answer["results"]["scenarios"]]


def test_reference_example():
    assert cash_ends(analyze(body())) == [44_000_000, 40_000_000, 30_400_000]


def test_annuity_payment_and_schedule():
    loan = analyze(body(loans=[LOAN]))["loans"][0]
    assert loan["computed_payment"] == 1_134_715
    assert loan["schedule"]["months"] == 12


def test_requests_do_not_share_anything():
    analyze(body(available_savings=999_000_000, loans=[LOAN]))
    answer = analyze(body())
    assert answer["loans"] == [] and cash_ends(answer)[0] == 44_000_000


def test_empty_household_has_no_results():
    answer = analyze({"household": {}})
    assert answer["empty"] and answer["results"] is None


def test_invalid_loan_blocks_the_run():
    bad = {**LOAN, "monthly_payment": 100}
    answer = analyze(body(loans=[{**bad, "confirmed": True}]))
    assert answer["blocked"] and answer["results"] is None
    assert client.post("/api/export/pdf", json=body(loans=[bad])).status_code == 409


def test_warning_needs_confirmation():
    short = {**LOAN, "monthly_payment": 800_000}
    assert analyze(body(loans=[short]))["blocked"]
    confirmed = analyze(body(loans=[{**short, "confirmed": True}]))
    assert not confirmed["blocked"] and confirmed["results"]


@pytest.mark.parametrize("change", [
    {"main_income": -1}, {"main_income": "secret-text"}, {"loans": [LOAN] * 21},
    {"reserve_months": 0}, {"passport": "secret-text"},
])
def test_bad_input_is_rejected_without_echoing_it(change):
    response = client.post("/api/analyze", json=body(**change))
    assert response.status_code == 422
    assert "secret-text" not in response.text


def test_oversized_request_is_rejected():
    assert client.post("/api/analyze", content=b"x" * 300_000).status_code == 413


@pytest.mark.parametrize("lang", ["en", "ru", "uz"])
def test_exports(lang):
    payload = body(lang, loans=[LOAN])
    xlsx = client.post("/api/export/xlsx", json=payload)
    assert load_workbook(BytesIO(xlsx.content)).sheetnames == SHEETS
    pdf = client.post("/api/export/pdf", json=payload)
    assert pdf.content.startswith(b"%PDF")


def test_nothing_is_written_or_logged(caplog):
    caplog.set_level(logging.DEBUG)
    writes, watching = [], [True]

    def audit(event, args):
        if watching and event == "open" and isinstance(args[1], str) \
                and set(args[1]) & set("wax+"):
            writes.append(str(args[0]))

    client.post("/api/export/pdf", json=body())  # fonts and imports load once
    sys.addaudithook(audit)
    payload = body(loans=[{**LOAN, "name": "secret-loan"}])
    analyze(payload)
    client.post("/api/export/xlsx", json=payload)
    client.post("/api/export/pdf", json=payload)
    watching.clear()
    assert not [w for w in writes if "__pycache__" not in w]
    assert "secret-loan" not in caplog.text


def test_failures_do_not_leak_values(caplog, monkeypatch):
    def boom(*args):
        raise RuntimeError("secret-value")

    monkeypatch.setattr(server.service, "analyze", boom)
    response = TestClient(server.app, raise_server_exceptions=False).post(
        "/api/analyze", json=body())
    assert response.status_code == 500
    assert "secret-value" not in response.text + caplog.text


def test_interface_is_built_and_served():
    page = client.get("/")
    assert page.status_code == 200 and 'id="root"' in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]
    assert client.get("/healthz").text == "ok"


def test_every_text_has_three_languages():
    assert all(len(v) == 3 and all(v) for v in T.values())


def test_interface_uses_only_known_texts():
    import re
    source = "".join(p.read_text(encoding="utf-8") for p in
                     Path(server.__file__).parent.glob("frontend/src/**/*.tsx"))
    used = set(re.findall(r'\bt\("([a-zA-Z0-9_]+)"', source))
    assert used and not used - set(T)
