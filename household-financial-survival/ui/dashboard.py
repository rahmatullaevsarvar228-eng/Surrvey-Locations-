"""Key indicators, scenario overview, insights and charts."""
from __future__ import annotations

import html

import streamlit as st

from core import calculations as calc
from core.strategies import run_scenarios

from . import charts
from .common import cards, ready_household, shock, table, tr
from .formatting import display, insights, money, percent, summary_rows


def overview(results) -> None:
    columns = [summary_rows(summary, tr) for _, summary in results]
    header = [tr("metric")] + [tr(f"scn_{r.scenario.code}") for r, _ in results]
    table(header, [[columns[0][i][0]] + [display(c[i][1]) for c in columns]
                   for i in range(len(columns[0]))])


def plot(fig, key: str) -> None:
    with st.container(border=True, key=f"panel_{key}"):
        st.plotly_chart(fig, width="stretch", theme=None, key=f"chart_{key}",
                        config={"displayModeBar": False})


def verdicts(results) -> None:
    """The main question first: does the money last in each scenario?"""
    parts = []
    for result, s in results:
        short = s.months_with_deficit > 0
        # the large figure answers the question: what is missing, or what is left
        if short:
            state = tr("state_short", m=s.first_deficit_month)
            value, label = s.total_deficit, tr("total_deficit")
            extra = f'{tr("months_deficit")}: {s.months_with_deficit}'
        else:
            state = tr("state_ok")
            value, label = s.cash_end, tr("cash_end")
            extra = f'{tr("min_cash")}: {money(s.min_cash)}'
        parts.append(
            f'<div class="verdict{" short" if short else ""}">'
            f'<div class="name">{html.escape(tr("scn_" + result.scenario.code))}</div>'
            f'<div class="state">{html.escape(state)}</div>'
            f'<div class="value">{money(value)}</div>'
            f'<div class="sub">{html.escape(label)}, {tr("uzs")}</div>'
            f'<div class="sub">{html.escape(extra)}</div></div>')
    st.markdown(f'<div class="verdicts">{"".join(parts)}</div>', unsafe_allow_html=True)


def page() -> None:
    h = ready_household()
    if h is None:
        return
    results = run_scenarios(h, shock())
    verdicts(results)

    flow = calc.monthly_cash_flow(h)
    burden = calc.debt_burden(h)
    target = calc.reserve_target(h)
    total_cov = calc.coverage(calc.total_savings(h), target)
    uzs = tr("uzs")
    st.subheader(tr("today"))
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

    st.subheader(tr("insights"))
    with st.container(border=True, key="panel_insights"):
        st.markdown("\n".join(f"- {line}" for line in insights(h, results, tr)))

    plot(charts.cash_balance(results, tr), "cash")
    plot(charts.scenario_comparison(results, tr), "compare")

    st.subheader(tr("overview"))
    st.caption(tr("no_prepay_note"))
    overview(results)
