"""Privacy: sessions do not share data, nothing is written to disk or logs."""
import logging
import os
import re
import sys
from pathlib import Path

from conftest import M, household, loan
from streamlit.testing.v1 import AppTest

from core.models import ShockParams
from reports.excel import build_excel
from reports.pdf import build_pdf
from ui.i18n import translate

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
SOURCES = [ROOT / "app.py", *ROOT.glob("core/*.py"), *ROOT.glob("ui/*.py"),
           *ROOT.glob("reports/*.py")]


def session():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def go(at, page):
    at.session_state["w_page"] = page
    at.run()
    assert not at.exception, at.exception
    return at


def enter_income(at, value):
    go(at, "nav_income")
    at.number_input(key="w_main_income").set_value(value).run()


def screen(at):
    return " ".join(m.value for m in at.markdown
                    if not m.value.startswith("<style>"))


def test_two_sessions_never_see_each_other():
    a, b = session(), session()
    enter_income(a, 10 * M)
    enter_income(b, 15 * M)
    go(a, "nav_dashboard")
    go(b, "nav_dashboard")
    assert "10 000 000" in screen(a) and "15 000 000" not in screen(a)
    assert "15 000 000" in screen(b) and "10 000 000" not in screen(b)
    assert a.session_state.data["main_income"] == 10 * M
    assert b.session_state.data["main_income"] == 15 * M
    fresh = session()
    assert fresh.session_state.data["main_income"] == 0


def test_reset_clears_one_session_only():
    a, b = session(), session()
    enter_income(a, 10 * M)
    enter_income(b, 15 * M)
    go(a, "nav_loans")
    next(x for x in a.button if "Add loan" in x.label).click().run()
    go(a, "nav_stress")
    a.slider(key="w_income_drop_pct").set_value(60.0).run()
    a.button(key="reset_confirm").click().run()
    assert not a.exception
    d = a.session_state.data
    assert d["main_income"] == 0 and d["loans"] == []
    assert d["shock"] == dict(ShockParams().__dict__)
    go(a, "nav_dashboard")
    assert "<table>" not in screen(a)  # no old results, only the "enter data" hint
    assert "10 000 000" not in screen(a)
    go(a, "nav_income")
    assert a.number_input(key="w_main_income").value == 0
    assert b.session_state.data["main_income"] == 15 * M


def test_no_shared_state_or_storage_in_the_source():
    forbidden = re.compile(r"cache_data|cache_resource|lru_cache|functools\.cache|"
                           r"localStorage|sqlite|\bglobal\b|itertools")
    for path in SOURCES:
        assert not forbidden.search(path.read_text(encoding="utf-8")), path


def test_module_level_containers_are_not_modified():
    def snapshot():
        return {(name, key): repr(value)
                for name, module in list(sys.modules.items())
                if name.split(".")[0] in ("core", "ui", "reports")
                for key, value in vars(module).items()
                if isinstance(value, (list, dict, set)) and not key.startswith("__")}

    go(session(), "nav_dashboard")
    before = snapshot()
    at = session()
    enter_income(at, 12 * M)
    for page in ("nav_loans", "nav_dashboard", "nav_strategy", "nav_reports"):
        go(at, page)
    after = snapshot()
    assert {k: after[k] for k in before} == before


_writes: list = []
_recording = [False]


def _audit(event, args):
    if not (_recording[0] and event == "open"):
        return
    path, mode, flags = args
    writing = (isinstance(mode, str) and set(mode) & set("wax+")) or (
        isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR))
    if writing and "__pycache__" not in str(path) and str(path) != os.devnull:
        _writes.append(str(path))


sys.addaudithook(_audit)


def test_exports_and_pages_write_no_files():
    h = household(available=20 * M, loans=[loan()])
    tr = lambda key, **kw: translate("en", key, **kw)  # noqa: E731
    args = (h, ShockParams(), M, tr, {"members": 2})
    build_excel(*args), build_pdf(*args)  # load libraries and fonts first
    at = session()
    go(at, "nav_reports")
    _writes.clear()
    _recording[0] = True
    try:
        assert build_excel(*args).startswith(b"PK")
        assert build_pdf(*args).startswith(b"%PDF")
        enter_income(at, 11 * M)
        go(at, "nav_reports")
    finally:
        _recording[0] = False
    assert _writes == []


def test_user_data_is_not_logged_even_when_a_page_fails(caplog, capfd, monkeypatch):
    import ui.dashboard

    secret = "13371337"
    at = session()
    enter_income(at, float(secret))

    def fail():
        raise ValueError(f"bad value {secret}")

    monkeypatch.setattr(ui.dashboard, "page", fail)
    # PAGES is built on every run, so it picks up the failing page
    with caplog.at_level(logging.DEBUG):
        go(at, "nav_dashboard")
    assert any(translate("en", "page_error") == e.value for e in at.error)
    assert "Page nav_dashboard failed: ValueError" in caplog.text
    out = capfd.readouterr()
    assert secret not in caplog.text + out.out + out.err
