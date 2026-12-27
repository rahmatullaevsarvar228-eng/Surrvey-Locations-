"""Interface smoke tests and exports (headless)."""
from io import BytesIO
from pathlib import Path

import pytest
from conftest import M, household, loan
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from core.models import ShockParams
from reports.excel import SHEETS, build_excel
from reports.pdf import build_pdf
from ui.i18n import translate

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["nav_dashboard", "nav_profile", "nav_income", "nav_savings", "nav_loans",
         "nav_stress", "nav_strategy", "nav_reports", "nav_settings"]


def app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def go(at, page):
    # set through state: option labels are translated and unknown to the test
    at.session_state["w_page"] = page
    at.run()
    assert not at.exception, at.exception
    failed = {translate(lang, "page_error") for lang in ("en", "ru")}
    assert not failed & {e.value for e in at.error}
    return at


def html_of(at):
    """Verdicts, cards and comparison tables, without the style sheet."""
    return " ".join(m.value for m in at.markdown if not m.value.startswith("<style>"))


def fill(at):
    go(at, "nav_income")
    at.number_input(key="w_main_income").set_value(10 * M).run()
    food = next(e for e in at.session_state.data["expenses"] if e["key"] == "cat_food")
    at.number_input(key=f"w_amount_{food['id']}").set_value(6 * M).run()
    go(at, "nav_savings")
    at.number_input(key="w_available_savings").set_value(20 * M).run()
    go(at, "nav_loans")
    next(b for b in at.button if "Add loan" in b.label).click().run()
    i = at.session_state.data["loans"][0]["id"]
    at.number_input(key=f"w_bal_{i}").set_value(12 * M).run()
    at.number_input(key=f"w_rate_{i}").set_value(24.0).run()
    return i


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_every_page_renders_empty_and_filled(lang):
    at = app()
    at.radio(key="w_lang").set_value(lang).run()
    for page in PAGES:
        go(at, page)


def test_user_flow_keeps_data_between_pages():
    at = app()
    i = fill(at)
    # no payment yet: the simulation is blocked with an explanation
    go(at, "nav_dashboard")
    assert any("paused" in e.value for e in at.error)
    go(at, "nav_loans")
    at.button(key=f"use_{i}").click().run()
    assert at.session_state.data["loans"][0]["monthly_payment"] == 1_134_715
    for page in PAGES:
        go(at, page)
    d = at.session_state.data
    assert d["main_income"] == 10 * M and d["available_savings"] == 20 * M
    go(at, "nav_dashboard")
    assert not at.error
    assert "<table>" in html_of(at)


def test_warning_needs_confirmation():
    at = app()
    i = fill(at)
    at.number_input(key=f"w_pay_{i}").set_value(800_000.0).run()
    go(at, "nav_stress")
    assert at.error
    go(at, "nav_loans")
    at.checkbox(key=f"w_conf_{i}").check().run()
    go(at, "nav_stress")
    assert not at.error
    # changing the loan withdraws the confirmation
    go(at, "nav_loans")
    at.number_input(key=f"w_rate_{i}").set_value(30.0).run()
    go(at, "nav_stress")
    assert at.error


def test_category_rename_add_and_delete():
    at = app()
    go(at, "nav_income")
    first = at.session_state.data["expenses"][0]
    at.text_input(key=f"w_name_{first['id']}_en").set_value("Mortgage").run()
    go(at, "nav_dashboard")
    go(at, "nav_income")
    assert at.session_state.data["expenses"][0]["name"] == "Mortgage"
    assert at.text_input(key=f"w_name_{first['id']}_own").value == "Mortgage"
    count = len(at.session_state.data["expenses"])
    at.button(key="add_essential").click().run()
    assert len(at.session_state.data["expenses"]) == count + 1
    at.button(key=f"del_{first['id']}").click().run()
    assert len(at.session_state.data["expenses"]) == count


def test_shock_sliders_recalculate():
    at = app()
    fill(at)
    go(at, "nav_loans")
    at.button(key=f"use_{at.session_state.data['loans'][0]['id']}").click().run()
    go(at, "nav_stress")
    before = html_of(at)
    at.slider(key="w_income_drop_pct").set_value(60.0).run()
    assert html_of(at) != before
    go(at, "nav_dashboard")
    go(at, "nav_stress")
    assert at.slider(key="w_income_drop_pct").value == 60.0


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_exports(lang):
    h = household(essential=6 * M, available=20 * M, protected=M,
                  loans=[loan(name='=1+1 <b>&"Ипотека"')])
    tr = lambda key, **kw: translate(lang, key, **kw)  # noqa: E731
    args = (h, ShockParams(), 7 * M, tr, {"members": 3})
    wb = load_workbook(BytesIO(build_excel(*args)))
    assert wb.sheetnames == SHEETS
    cell = wb["Loans"]["A2"]
    assert cell.value.startswith("=1+1") and cell.data_type == "s"
    # 3 scenarios + 3 x 2 strategies, 12 months each, plus the header
    assert wb["Monthly Simulation"].max_row == 9 * 12 + 1
    assert build_pdf(*args).startswith(b"%PDF")


def test_exports_without_loans_and_income():
    h = household(income=0, essential=0)
    tr = lambda key, **kw: translate("en", key, **kw)  # noqa: E731
    args = (h, ShockParams(), 0.0, tr, {})
    assert build_excel(*args)
    assert build_pdf(*args).startswith(b"%PDF")
