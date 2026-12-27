"""Key indicators, scenario overview, insights and charts."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import calculations as calc
from core.strategies import run_scenarios

from . import charts
from .common import cards, ready_household, shock, tr
from .formatting import display, insights, money, percent, summary_rows


def overview_table(results) -> pd.DataFrame:
    table: dict[str, list[str]] = {}
    for result, summary in results:
        rows = summary_rows(summary, tr)
        table.setdefault(tr("metric"), [label for label, _ in rows])
        table[tr(f"scn_{result.scenario.code}")] = [display(v) for _, v in rows]
    return pd.DataFrame(table)


def plot(fig) -> None:
    st.plotly_chart(fig, width="stretch", theme=None)


def page() -> None:
    h = ready_household()
    if h is None:
        return
    flow = calc.monthly_cash_flow(h)
    burden = calc.debt_burden(h)
    target = calc.reserve_target(h)
    total_cov = calc.coverage(calc.total_savings(h), target)
    uzs = tr("uzs")
    cards([
        (tr("total_income"), money(calc.total_income(h)), tr("help_income"), uzs, ""),
        (tr("total_expenses"), money(calc.total_expenses(h)), tr("help_expenses"), uzs, ""),
        (tr("monthly_cash_flow"), money(flow), tr("help_flow"), uzs,
         "bad" if flow < 0 else "good"),
        (tr("available_savings"), money(h.available_savings), tr("available_help"), uzs, ""),
        (tr("protected_savings"), money(h.protected_savings), tr("protected_help"), uzs, ""),
        (tr("total_debt"), money(calc.total_debt(h)), tr("help_debt"), uzs, ""),
        (tr("debt_burden"), tr("na") if burden is None else f"{burden:.1f}%",
         tr("help_burden"), "", ""),
        (tr("reserve_coverage"), percent(total_cov, tr), tr("help_coverage"),
         tr("available_only", value=percent(
             calc.coverage(h.available_savings, target), tr)), ""),
    ])

    results = run_scenarios(h, shock())
    st.subheader(tr("overview"))
    st.caption(tr("no_prepay_note"))
    st.dataframe(overview_table(results), hide_index=True, width="stretch",
                 height="content")

    st.subheader(tr("insights"))
    for line in insights(h, results, tr):
        st.markdown(f"- {line}")

    plot(charts.cash_balance(results, tr))
    plot(charts.scenario_comparison(results, tr))
