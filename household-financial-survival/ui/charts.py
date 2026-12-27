"""Plotly figures."""
from __future__ import annotations

import textwrap

import plotly.graph_objects as go

from core.debt import amortize
from core.models import HORIZON_MONTHS

from .formatting import loan_name

COLORS = {"A": "#0F766E", "B": "#B45309", "C": "#BE123C"}
PALETTE = ["#0F766E", "#2563EB", "#B45309", "#7C3AED", "#BE123C", "#475569"]
HOVER = "%{y:,.0f}"


def _layout(fig: go.Figure, title: str, tr, x_title: bool = True) -> go.Figure:
    fig.update_layout(
        title=title, template="plotly_white", hovermode="x unified",
        separators=". ", height=380, margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", y=-0.25),
        yaxis_title=tr("uzs"), xaxis_title=tr("month") if x_title else None,
        font=dict(color="#1E293B"), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
    fig.update_yaxes(tickformat="~s")
    return fig


def _line(x, y, name, color, dash=None):
    return go.Scatter(x=x, y=y, name=name, mode="lines+markers",
                      line=dict(color=color, width=2.5, dash=dash),
                      hovertemplate=HOVER)


def cash_balance(results, tr) -> go.Figure:
    fig = go.Figure()
    for r, _ in results:
        code = r.scenario.code
        fig.add_trace(_line(list(range(13))[: len(r.months) + 1],
                            [r.initial_cash] + [m.ending_cash for m in r.months],
                            tr(f"scn_{code}"), COLORS[code]))
    return _layout(fig, tr("ch_cash"), tr)


def strategy_cash(pair, tr) -> go.Figure:
    fig = go.Figure()
    for o, color in zip(pair, ["#0F766E", "#2563EB"]):
        fig.add_trace(_line(
            list(range(len(o.result.months) + 1)),
            [o.result.initial_cash] + [m.ending_cash for m in o.result.months],
            tr(o.strategy), color))
    return _layout(fig, tr("ch_cash"), tr)


def income_vs_expenses(result, tr) -> go.Figure:
    x = [m.month for m in result.months]
    fig = go.Figure()
    for key, attr, color in [("col_essential", "essential", "#64748B"),
                             ("col_discretionary", "discretionary", "#CBD5E1"),
                             ("col_debt", "debt_payment", "#B45309")]:
        fig.add_trace(go.Bar(x=x, y=[getattr(m, attr) for m in result.months],
                             name=tr(key), marker_color=color, hovertemplate=HOVER))
    fig.add_trace(_line(x, [m.income for m in result.months], tr("col_income"),
                        "#0F766E"))
    fig.update_layout(barmode="stack")
    return _layout(fig, tr("ch_income"), tr)


def debt_balance(h, result, tr) -> go.Figure:
    fig = go.Figure()
    for i, loan in enumerate(h.loans):
        x = list(range(HORIZON_MONTHS + 1))
        y = [loan.balance] + [m.loan_balances[i] for m in result.months]
        fig.add_trace(_line(x, y, loan_name(loan, i, tr), PALETTE[i % len(PALETTE)]))
    return _layout(fig, tr("ch_debt"), tr)


def full_schedule(h, tr) -> go.Figure:
    """Balance of each loan until it is fully repaid with mandatory payments."""
    fig = go.Figure()
    for i, loan in enumerate(h.loans):
        rows = amortize(loan).rows
        fig.add_trace(go.Scatter(
            x=[0] + [r.month for r in rows],
            y=[loan.balance] + [r.closing_balance for r in rows],
            name=loan_name(loan, i, tr), mode="lines", hovertemplate=HOVER,
            line=dict(color=PALETTE[i % len(PALETTE)], width=2.5)))
    return _layout(fig, tr("ch_debt"), tr)


def scenario_comparison(results, tr) -> go.Figure:
    """Horizontal bars: long labels stay readable on a narrow screen."""
    fig = go.Figure()
    labels = [textwrap.fill(tr(key), 16).replace("\n", "<br>")
              for key in ("cash_end", "min_cash", "total_deficit", "remaining_debt")]
    for r, s in results:
        code = r.scenario.code
        fig.add_trace(go.Bar(
            y=labels, x=[s.cash_end, s.min_cash, s.total_deficit, s.remaining_debt],
            orientation="h", name=tr(f"scn_{code}"), marker_color=COLORS[code],
            hovertemplate="%{x:,.0f}"))
    fig = _layout(fig, tr("ch_compare"), tr, x_title=False)
    fig.update_layout(barmode="group", hovermode="y unified", height=420,
                      yaxis_title=None, xaxis_title=tr("uzs"))
    fig.update_yaxes(autorange="reversed", tickformat=None)
    fig.update_xaxes(tickformat="~s")
    return fig


def savings_recovery(result, tr) -> go.Figure:
    x = list(range(len(result.months) + 1))
    fig = go.Figure()
    fig.add_trace(_line(x, [result.initial_cash] + [m.ending_cash for m in result.months],
                        tr("available_savings"), "#0F766E"))
    fig.add_trace(_line(x, [result.initial_total_savings]
                        + [m.total_savings for m in result.months],
                        tr("total_savings"), "#2563EB"))
    for value, key, color in [(result.initial_cash, "initial_level", "#64748B"),
                              (result.reserve_target, "reserve_target", "#B45309")]:
        fig.add_trace(go.Scatter(x=x, y=[value] * len(x), name=tr(key), mode="lines",
                                 line=dict(color=color, dash="dash"),
                                 hovertemplate=HOVER))
    title = f"{tr('ch_recovery')}: {tr('scn_' + result.scenario.code)}"
    return _layout(fig, title, tr)
