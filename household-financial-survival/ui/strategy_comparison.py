"""Reserve First versus Debt Repayment First."""
from __future__ import annotations

import streamlit as st

from core.simulation import DEBT_FIRST, RESERVE_FIRST
from core.strategies import compare_strategies, default_cash_buffer

from . import charts
from .common import (bound, cash_buffer, data, money_input, ready_household, shock,
                     table, tr)
from .dashboard import plot
from .formatting import display, money, percent, strategy_rows


def tradeoffs(outcomes, tr) -> list[str]:
    out = []
    for code in "ABC":
        a, b = [o for o in outcomes if o.scenario_code == code]
        if a.summary.prepaid <= 0 and b.summary.prepaid <= 0:
            out.append(tr("to_none", s=code))
            continue
        saving = b.net_saving - a.net_saving
        if saving > 0.5:
            out.append(tr("to_interest", s=code, v=money(saving)))
        liquidity = a.summary.cash_end - b.summary.cash_end
        if liquidity > 0.5:
            out.append(tr("to_liquidity", s=code, v=money(liquidity)))
        out.append(tr("to_deficit", s=code, a=a.summary.months_with_deficit,
                      b=b.summary.months_with_deficit))
        out.append(tr("to_reserve", s=code, a=percent(a.summary.total_coverage, tr),
                      b=percent(b.summary.total_coverage, tr)))
    return out


def strategy_table(pair, tr) -> None:
    a, b = pair
    rows_a, rows_b = strategy_rows(a, tr), strategy_rows(b, tr)
    table([tr("metric"), tr(RESERVE_FIRST), tr(DEBT_FIRST)],
          [[x[0], display(x[1]), display(y[1])] for x, y in zip(rows_a, rows_b)])


def page() -> None:
    d = data()
    st.markdown(f"**{tr(RESERVE_FIRST)}**: {tr('reserve_first_desc')}")
    st.markdown(f"**{tr(DEBT_FIRST)}**: {tr('debt_first_desc')}")

    h = ready_household()
    if h is None:
        return
    bound(st.checkbox, tr("buffer_auto"), d, "buffer_auto")
    if d["buffer_auto"]:
        st.caption(tr("buffer_default", value=money(default_cash_buffer(h))))
    else:
        money_input(tr("cash_buffer"), d, "cash_buffer")

    if not h.loans:
        st.info(tr("no_loans_strategy"))
    outcomes = compare_strategies(h, shock(), cash_buffer(h))
    tabs = st.tabs([tr(f"scn_{c}") for c in "ABC"])
    for tab, code in zip(tabs, "ABC"):
        pair = [o for o in outcomes if o.scenario_code == code]
        with tab:
            strategy_table(pair, tr)
            plot(charts.strategy_cash(pair, tr), f"cash_{code}")
            if h.loans:
                for o in pair:
                    st.subheader(tr(o.strategy))
                    plot(charts.debt_balance(h, o.result, tr), f"debt_{code}_{o.strategy}")

    st.subheader(tr("tradeoffs"))
    for line in tradeoffs(outcomes, tr):
        st.markdown(f"- {line}")
    st.caption(tr("tradeoff_note"))
