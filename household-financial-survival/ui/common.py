"""Session state, persistent widgets and small building blocks.

Streamlit forgets the state of widgets that are not on screen, so all values live
in plain objects in st.session_state and widgets only edit them.
"""
from __future__ import annotations

import html

import streamlit as st

from core.debt import LoanIssue, validate_loan
from core.models import Household, ShockParams

from .formatting import loan_name, money
from .i18n import translate

DEFAULT_CATEGORIES = (
    ("cat_housing", True), ("cat_utilities", True), ("cat_food", True),
    ("cat_transport", True), ("cat_health", True), ("cat_education", True),
    ("cat_other_essential", True), ("cat_entertainment", False),
    ("cat_restaurants", False), ("cat_shopping", False), ("cat_travel", False),
    ("cat_other_discretionary", False),
)


def new_id() -> int:
    """Widget ids are numbered per session: nothing is shared between users."""
    st.session_state.ids = st.session_state.get("ids", 0) + 1
    return st.session_state.ids


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("lang", "en")
    if "data" in ss:
        return
    ss.data = {
        "members": 1,
        "main_income": 0.0, "additional_income": 0.0, "other_income": 0.0,
        "irregular_income": 0.0, "include_irregular": False,
        "expenses": [{"id": new_id(), "key": key, "name": None, "amount": 0.0,
                      "essential": essential}
                     for key, essential in DEFAULT_CATEGORIES],
        "available_savings": 0.0, "protected_savings": 0.0, "reserve_months": 3.0,
        "loans": [],
        "shock": dict(ShockParams().__dict__),
        "buffer_auto": True, "cash_buffer": 0.0,
    }


def go_to(page: str) -> None:
    st.session_state.w_page = page


def table(header: list[str], rows: list[list[str]]) -> None:
    """A light comparison table: first column sticks when scrolled sideways."""
    def row(cells, tag):
        return "<tr>" + "".join(f"<{tag}>{html.escape(str(c))}</{tag}>"
                                for c in cells) + "</tr>"

    body = "".join(row(r, "td") for r in rows)
    st.markdown(f'<div class="tbl"><table><thead>{row(header, "th")}</thead>'
                f"<tbody>{body}</tbody></table></div>", unsafe_allow_html=True)


def tr(key: str, **kw) -> str:
    return translate(st.session_state.get("lang", "en"), key, **kw)


def data() -> dict:
    return st.session_state.data


def bound(widget, label: str, store: dict, field: str, key: str | None = None, **kw):
    """A widget that reads and writes store[field]."""
    key = key or f"w_{field}"
    if key not in st.session_state:
        st.session_state[key] = store[field]
    store[field] = widget(label, key=key, **kw)
    return store[field]


def money_input(label: str, store: dict, field: str, key: str | None = None, **kw):
    value = bound(st.number_input, label, store, field, key=key, min_value=0.0,
                  max_value=1e15, step=100_000.0, format="%.0f", **kw)
    # the line stays when empty, so the fields below do not jump while typing
    st.caption(f"{money(value)} {tr('uzs')}" if value else "\u00a0")
    return value


def category_name(row: dict) -> str:
    return row["name"] if row["name"] is not None else tr(row["key"])


def household() -> Household:
    from core.models import Expense, Loan

    d = data()
    loans = [Loan(
        name=l["name"], balance=l["balance"] or 0.0, annual_rate=l["annual_rate"] or 0.0,
        monthly_payment=l["monthly_payment"] or 0.0,
        remaining_months=int(l["remaining_months"] or 0),
        original_amount=l["original_amount"] or None,
        next_payment_date=str(l["next_date"]) if l["next_date"] else None,
        prepayment_fee_pct=l["fee_pct"] or 0.0,
        prepayment_fee_fixed=l["fee_fixed"] or 0.0) for l in d["loans"]]
    return Household(
        main_income=d["main_income"] or 0.0,
        additional_income=d["additional_income"] or 0.0,
        other_income=d["other_income"] or 0.0,
        irregular_income=d["irregular_income"] or 0.0,
        include_irregular=d["include_irregular"],
        expenses=[Expense(category_name(e), e["amount"] or 0.0, e["essential"])
                  for e in d["expenses"]],
        available_savings=d["available_savings"] or 0.0,
        protected_savings=d["protected_savings"] or 0.0,
        loans=loans, reserve_months=d["reserve_months"] or 0.0)


def shock() -> ShockParams:
    return ShockParams(**data()["shock"])


def cash_buffer(h: Household) -> float:
    from core.strategies import default_cash_buffer
    d = data()
    return default_cash_buffer(h) if d["buffer_auto"] else (d["cash_buffer"] or 0.0)


def confirmation_signature(row: dict) -> tuple:
    """A confirmation is only valid for the values it was given for."""
    return (row["balance"], row["annual_rate"], row["monthly_payment"],
            row["remaining_months"])


def is_confirmed(row: dict) -> bool:
    return row.get("confirmed") == confirmation_signature(row)


def issue_text(issue: LoanIssue) -> str:
    value = ""
    if issue.value is not None:
        value = (str(int(issue.value)) if issue.code == "repaid_early"
                 else money(issue.value))
    return tr(f"issue_{issue.code}", value=value)


def blocked_loans(h: Household) -> list[str]:
    names = []
    for i, (loan, row) in enumerate(zip(h.loans, data()["loans"])):
        severities = {x.severity for x in validate_loan(loan)}
        if "error" in severities or ("warning" in severities and not is_confirmed(row)):
            names.append(loan_name(loan, i, tr))
    return names


def ready_household() -> Household | None:
    """The household if it can be simulated; otherwise explain why not."""
    h = household()
    blocked = blocked_loans(h)
    if blocked:
        st.error(tr("loans_blocked", value=", ".join(blocked)))
        return None
    if not (h.main_income or h.additional_income or h.other_income
            or any(e.amount for e in h.expenses) or h.loans):
        with st.container(border=True, key="panel_empty"):
            st.markdown(tr("need_data"))
            st.button(tr("enter_data"), type="primary", key="enter_data",
                      on_click=go_to, args=("nav_income",))
        return None
    return h


def cards(items) -> None:
    """items: (label, value, help, sub-text, tone) tuples."""
    parts = []
    for label, value, help_text, sub, tone in items:
        hint = f'<span title="{html.escape(help_text)}">?</span>' if help_text else ""
        parts.append(
            f'<div class="card {tone}"><div class="label">{html.escape(label)}{hint}</div>'
            f'<div class="value">{html.escape(value)}</div>'
            f'<div class="sub">{html.escape(sub)}</div></div>')
    st.markdown(f'<div class="cards">{"".join(parts)}</div>', unsafe_allow_html=True)
