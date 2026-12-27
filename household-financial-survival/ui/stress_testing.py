"""Shock parameters and the three scenarios."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.models import HORIZON_MONTHS, ShockParams
from core.strategies import run_scenarios

from . import charts
from .common import bound, data, ready_household, shock, tr
from .dashboard import overview, plot
from .formatting import money, month_rows, scenario_description


def _reset() -> None:
    data()["shock"].update(ShockParams().__dict__)
    for field in ShockParams().__dict__:
        st.session_state.pop(f"w_{field}", None)


def page() -> None:
    s = data()["shock"]
    st.subheader(tr("shock_params"))
    with st.container(border=True, key="panel_shock"):
        a, b = st.columns(2)
        with a:
            bound(st.slider, tr("income_drop"), s, "income_drop_pct",
                  min_value=0.0, max_value=100.0, step=5.0, format="%.0f")
            bound(st.slider, tr("income_months"), s, "income_drop_months",
                  min_value=0, max_value=HORIZON_MONTHS)
        with b:
            bound(st.slider, tr("expense_up"), s, "expense_increase_pct",
                  min_value=0.0, max_value=100.0, step=5.0, format="%.0f")
            bound(st.slider, tr("expense_start"), s, "expense_start_month",
                  min_value=1, max_value=HORIZON_MONTHS)
            bound(st.slider, tr("expense_duration"), s, "expense_duration_months",
                  min_value=1, max_value=HORIZON_MONTHS)
    st.button(tr("reset_defaults"), on_click=_reset)

    for code in "ABC":
        st.caption(f"**{tr('scn_' + code)}.** {scenario_description(code, shock(), tr)}")

    h = ready_household()
    if h is None:
        return
    st.caption(tr("no_prepay_note"))
    results = run_scenarios(h, shock())
    overview(results)
    plot(charts.cash_balance(results, tr), "cash")

    code = st.radio(tr("scenario"), list("ABC"), horizontal=True, key="w_detail",
                    format_func=lambda c: tr(f"scn_{c}"), index=1)
    result = results["ABC".index(code)][0]
    plot(charts.income_vs_expenses(result, tr), "income")
    plot(charts.savings_recovery(result, tr), "recovery")
    if h.loans:
        plot(charts.debt_balance(h, result, tr), "debt")
    st.subheader(tr("monthly_detail"))
    frame = pd.DataFrame(month_rows(result, tr))
    for column in frame.columns[1:]:
        frame[column] = frame[column].map(money)
    st.dataframe(frame, hide_index=True, width="stretch", height=455)
