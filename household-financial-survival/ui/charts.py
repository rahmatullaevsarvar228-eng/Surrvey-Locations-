"""Plotly figures."""
from __future__ import annotations

import textwrap

import plotly.graph_objects as go

from core.debt import amortize
from core.models import HORIZON_MONTHS

from .formatting import loan_name

# checked for colour-vision deficiencies with a palette validator
COLORS = {"A": "#2a78d6", "B": "#eb6834", "C": "#4a3aa7"}
DASHES = {"A": None, "B": "dash", "C": "dot"}  # overlapping lines stay visible
PALETTE = ["#2a78d6", "#1baf7a", "#eb6834", "#4a3aa7", "#e34948", "#eda100"]
HOVER = "%{y:,.0f}"


def _layout(fig: go.Figure, title: str, tr, x_title: bool = True) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.01, xref="container", font=dict(size=15, color="#101828")),
        template="plotly_white", hovermode="x unified", separators=". ",
        height=360, margin=dict(l=8, r=8, t=48, b=8),
        legend=dict(orientation="h", y=-0.22),
        yaxis_title=tr("uzs"), xaxis_title=tr("month") if x_title else None,
        font=dict(family="Inter, sans-serif", size=12, color="#475467"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(gridcolor="#F2F4F7", zeroline=False)
    fig.update_yaxes(tickformat="~s", gridcolor="#EAECF0", zeroline=False)
    return fig


def _line(x, y, name, color, dash=None):
    return go.Scatter(x=x, y=y, name=name, mode="lines",
                      line=dict(color=color, width=2, dash=dash),
                      hovertemplate=HOVER)


def cash_balance(results, tr) -> go.Figure:
    fig = go.Figure()
    for r, _ in results:
        code = r.scenario.code
        fig.add_trace(_line(list(range(13))[: len(r.months) + 1],
                            [r.initial_cash] + [m.ending_cash for m in r.months],
                            tr(f"scn_{code}"), COLORS[code], DASHES[code]))
    return _layout(fig, tr("ch_cash"), tr)


def strategy_cash(pair, tr) -> go.Figure:
    fig = go.Figure()
    for o, color, dash in zip(pair, [PALETTE[0], PALETTE[2]], [None, "dash"]):
        fig.add_trace(_line(
            list(range(len(o.result.months) + 1)),
            [o.result.initial_cash] + [m.ending_cash for m in o.result.months],
            tr(o.strategy), color, dash))
    return _layout(fig, tr("ch_cash"), tr)


def income_vs_expenses(result, tr) -> go.Figure:
    x = [m.month for m in result.months]
    fig = go.Figure()
    for key, attr, color in [("col_essential", "essential", "#2a78d6"),
                             ("col_discretionary", "discretionary", "#9ec5f4"),
                             ("col_debt", "debt_payment", "#eb6834")]:
        fig.add_trace(go.Bar(x=x, y=[getattr(m, attr) for m in result.months],
                             name=tr(key), marker_color=color, hovertemplate=HOVER))
    fig.add_trace(_line(x, [m.income for m in result.months], tr("col_income"),
                        "#101828"))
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
    fig.update_layout(barmode="group", hovermode="y unified", bargap=0.3,
                      yaxis_title=None, xaxis_title=tr("uzs"))
    fig.update_yaxes(autorange="reversed", tickformat=None)
    fig.update_xaxes(tickformat="~s")
    return fig


def savings_recovery(result, tr) -> go.Figure:
    x = list(range(len(result.months) + 1))
    fig = go.Figure()
    fig.add_trace(_line(x, [result.initial_cash] + [m.ending_cash for m in result.months],
                        tr("available_savings"), PALETTE[0]))
    fig.add_trace(_line(x, [result.initial_total_savings]
                        + [m.total_savings for m in result.months],
                        tr("total_savings"), PALETTE[3]))
    for value, key, color in [(result.initial_cash, "initial_level", "#667085"),
                              (result.reserve_target, "reserve_target", "#eb6834")]:
        fig.add_trace(go.Scatter(x=x, y=[value] * len(x), name=tr(key), mode="lines",
                                 line=dict(color=color, dash="dash"),
                                 hovertemplate=HOVER))
    title = f"{tr('ch_recovery')}: {tr('scn_' + result.scenario.code)}"
    return _layout(fig, title, tr)
