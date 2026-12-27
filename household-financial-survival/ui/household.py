"""Input screens: profile, income and expenses, savings, loans."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import calculations as calc
from core.debt import amortize, annuity_payment, validate_loan
from core.models import HORIZON_MONTHS

from . import charts
from .common import (bound, cards, category_name, confirmation_signature, data,
                     household, is_confirmed, issue_text, money_input, new_id, tr)
from .formatting import loan_name, money, percent


def profile_page() -> None:
    d = data()
    st.info(tr("profile_hint"))
    a, b = st.columns(2)
    with a:
        bound(st.text_input, tr("household_name"), d, "household_name")
    with b:
        bound(st.number_input, tr("members"), d, "members", min_value=1,
              max_value=30, step=1)
    h = household()
    st.subheader(tr("profile_summary"))
    cards([
        (tr("total_income"), money(calc.total_income(h)), "", tr("uzs"), ""),
        (tr("total_expenses"), money(calc.total_expenses(h)), "", tr("uzs"), ""),
        (tr("total_savings"), money(calc.total_savings(h)), "", tr("uzs"), ""),
        (tr("total_debt"), money(calc.total_debt(h)), "", tr("uzs"), ""),
    ])


def income_page() -> None:
    d = data()
    st.subheader(tr("income"))
    a, b = st.columns(2)
    with a:
        money_input(tr("main_income"), d, "main_income")
        money_input(tr("other_income"), d, "other_income")
    with b:
        money_input(tr("additional_income"), d, "additional_income")
        money_input(tr("irregular_income"), d, "irregular_income")
        bound(st.checkbox, tr("include_irregular"), d, "include_irregular")

    st.subheader(tr("expenses"))
    for essential, title in [(True, "essential"), (False, "discretionary")]:
        st.markdown(f"**{tr(title)}**")
        for row in [e for e in d["expenses"] if e["essential"] == essential]:
            name_col, amount_col, del_col = st.columns([5, 4, 2])
            # an untouched default category follows the interface language
            suffix = st.session_state.lang if row["name"] is None else "own"
            key = f"w_name_{row['id']}_{suffix}"
            if key not in st.session_state:
                st.session_state[key] = category_name(row)
            name_col.text_input(tr("category"), key=key, label_visibility="collapsed",
                                on_change=_rename, args=(row, key))
            with amount_col:
                bound(st.number_input, tr("amount"), row, "amount",
                      key=f"w_amount_{row['id']}", min_value=0.0, max_value=1e15,
                      step=100_000.0, format="%.0f", label_visibility="collapsed")
            if del_col.button(tr("delete"), key=f"del_{row['id']}",
                              width="stretch"):
                d["expenses"].remove(row)
                st.rerun()
        if st.button(f"+ {tr('add_category')}", key=f"add_{title}"):
            d["expenses"].append({"id": new_id(), "key": "new_category",
                                  "name": None, "amount": 0.0,
                                  "essential": essential})
            st.rerun()

    h = household()
    st.divider()
    cards([
        (tr("total_income"), money(calc.total_income(h)), "", tr("uzs"), ""),
        (tr("total_essential"), money(calc.essential_expenses(h)), "", tr("uzs"), ""),
        (tr("total_discretionary"), money(calc.discretionary_expenses(h)), "",
         tr("uzs"), ""),
        (tr("total_expenses"), money(calc.total_expenses(h)), "", tr("uzs"), ""),
    ])


def savings_page() -> None:
    d = data()
    a, b = st.columns(2)
    with a:
        money_input(tr("available_savings"), d, "available_savings",
                    help=tr("available_help"))
    with b:
        money_input(tr("protected_savings"), d, "protected_savings",
                    help=tr("protected_help"))
    bound(st.number_input, tr("reserve_months"), d, "reserve_months",
          min_value=1.0, max_value=36.0, step=1.0, format="%.0f")

    h = household()
    target = calc.reserve_target(h)
    months = calc.reserve_in_months(h)
    cards([
        (tr("available_savings"), money(h.available_savings), tr("available_help"),
         tr("uzs"), ""),
        (tr("protected_savings"), money(h.protected_savings), tr("protected_help"),
         tr("uzs"), ""),
        (tr("total_savings"), money(calc.total_savings(h)), "", tr("uzs"), ""),
        (tr("reserve_target"), money(target),
         f"{h.reserve_months:g} {tr('reserve_formula')}", tr("uzs"), ""),
        (tr("total_coverage"),
         percent(calc.coverage(calc.total_savings(h), target), tr), "", "", ""),
        (tr("available_coverage"),
         percent(calc.coverage(h.available_savings, target), tr), "", "", ""),
        (tr("reserve_in_months"),
         tr("na") if months is None else f"{months:.1f} {tr('months_unit')}",
         tr("available_help"), "", ""),
    ])


def _new_loan() -> dict:
    return {"id": new_id(), "name": "", "original_amount": 0.0, "balance": 0.0,
            "annual_rate": 0.0, "monthly_payment": 0.0, "remaining_months": 12,
            "next_date": None, "fee_pct": 0.0, "fee_fixed": 0.0, "confirmed": None}


def _use_payment(row: dict, value: float) -> None:
    row["monthly_payment"] = value
    st.session_state[f"w_pay_{row['id']}"] = value


def _confirm(row: dict, key: str) -> None:
    row["confirmed"] = confirmation_signature(row) if st.session_state[key] else None


def _rename(row: dict, key: str) -> None:
    row["name"] = st.session_state[key]


def _loan_form(index: int, row: dict) -> None:
    i = row["id"]
    a, b = st.columns(2)
    with a:
        bound(st.text_input, tr("loan_name"), row, "name", key=f"w_ln_{i}")
        money_input(tr("balance"), row, "balance", key=f"w_bal_{i}")
        bound(st.number_input, tr("annual_rate"), row, "annual_rate",
              key=f"w_rate_{i}", min_value=0.0, max_value=500.0, step=0.5,
              format="%.2f")
        bound(st.number_input, tr("remaining_months"), row, "remaining_months",
              key=f"w_term_{i}", min_value=1, max_value=600, step=1)
        money_input(tr("monthly_payment"), row, "monthly_payment", key=f"w_pay_{i}")
    with b:
        money_input(tr("original_amount"), row, "original_amount", key=f"w_orig_{i}")
        bound(st.date_input, tr("next_date"), row, "next_date", key=f"w_date_{i}")
        bound(st.number_input, tr("fee_pct"), row, "fee_pct", key=f"w_fp_{i}",
              min_value=0.0, max_value=100.0, step=0.5, format="%.2f")
        money_input(tr("fee_fixed"), row, "fee_fixed", key=f"w_ff_{i}")
        st.selectbox(tr("schedule_type"), [tr("annuity")], key=f"w_type_{i}")

    loan = household().loans[index]
    if loan.balance > 0 and loan.remaining_months > 0:
        computed = float(round(annuity_payment(loan.balance, loan.annual_rate,
                                               loan.remaining_months)))
        left, right = st.columns([3, 2])
        left.markdown(f"{tr('calculated_payment')}: **{money(computed)} {tr('uzs')}**")
        right.button(tr("use_calculated"), key=f"use_{i}", on_click=_use_payment,
                     args=(row, computed))

    issues = validate_loan(loan)
    for issue in issues:
        {"error": st.error, "warning": st.warning, "info": st.info}[issue.severity](
            issue_text(issue))
    if any(x.severity == "warning" for x in issues):
        key = f"w_conf_{i}"
        # unticked again when the loan values differ from the confirmed ones
        if key not in st.session_state or not is_confirmed(row):
            st.session_state[key] = is_confirmed(row)
        st.checkbox(tr("confirm_loan"), key=key, on_change=_confirm, args=(row, key))

    if st.button(tr("delete"), key=f"del_loan_{i}"):
        data()["loans"].remove(row)
        st.rerun()


def loans_page() -> None:
    d = data()
    if not d["loans"]:
        st.info(tr("no_loans"))
    for index, row in enumerate(d["loans"]):
        # the label must stay constant while editing, or the panel collapses
        with st.expander(f"{tr('loan')} {index + 1}", expanded=True):
            _loan_form(index, row)
    if st.button(f"+ {tr('add_loan')}", type="primary"):
        d["loans"].append(_new_loan())
        st.rerun()

    h = household()
    valid = [(i, l) for i, l in enumerate(h.loans)
             if not any(x.severity == "error" for x in validate_loan(l))]
    if not valid:
        return
    st.subheader(tr("full_cost"))
    rows, schedules = [], {}
    for i, loan in valid:
        s = amortize(loan)
        schedules[loan_name(loan, i, tr)] = s
        rows.append({tr("loan_name"): loan_name(loan, i, tr),
                     tr("total_interest"): money(s.total_interest),
                     tr("balance_12"): money(s.balance_after(HORIZON_MONTHS)),
                     tr("payoff_period"): str(s.months)})
    if len(valid) > 1:
        rows.append({
            tr("loan_name"): tr("total"),
            tr("total_interest"): money(sum(s.total_interest for s in schedules.values())),
            tr("balance_12"): money(sum(s.balance_after(HORIZON_MONTHS)
                                        for s in schedules.values())),
            tr("payoff_period"): str(max(s.months for s in schedules.values()))})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    h.loans = [l for _, l in valid]
    st.plotly_chart(charts.full_schedule(h, tr), width="stretch", theme=None)

    name = st.selectbox(tr("schedule"), list(schedules), key="w_schedule")
    st.dataframe(pd.DataFrame([{
        tr("month"): r.month, tr("balance"): money(r.opening_balance),
        tr("col_interest"): money(r.interest), tr("col_debt"): money(r.payment),
        tr("col_debt_balance"): money(r.closing_balance)}
        for r in schedules[name].rows]), hide_index=True, width="stretch", height=300)
