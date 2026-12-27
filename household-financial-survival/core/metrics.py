"""Summary indicators derived from a simulation result."""
from __future__ import annotations

from dataclasses import dataclass

from . import calculations as calc
from .simulation import SimulationResult

# Sentinel values of the recovery indicators (otherwise: number of months).
NO_SHOCK = "no_shock"
NO_DRAWDOWN = "no_drawdown"
NOT_RECOVERED = "not_recovered"
NO_TARGET = "no_target"

EPS = 0.5  # half a sum: ignore floating point noise


def initial_savings_recovery(result: SimulationResult) -> int | str:
    """Months after the shock until available savings are back to the start level."""
    end = result.scenario.shock_end
    if end == 0:
        return NO_SHOCK
    start = result.initial_cash
    below = [m.month for m in result.months
             if m.ending_cash < start - EPS or m.deficit > EPS]
    if not below:
        return NO_DRAWDOWN
    for m in result.months:
        if (m.month >= max(end, below[0]) and m.ending_cash >= start - EPS
                and m.deficit <= EPS):
            return m.month - end
    return NOT_RECOVERED


def reserve_recovery(result: SimulationResult) -> int | str:
    """Months after the shock until total savings reach the reserve target."""
    target = result.reserve_target
    if target <= 0:
        return NO_TARGET
    end = result.scenario.shock_end
    if end == 0 and result.initial_total_savings >= target - EPS:
        return 0
    for m in result.months:
        if m.month >= end and m.total_savings >= target - EPS:
            return m.month - end
    return NOT_RECOVERED


@dataclass
class Summary:
    cash_end: float
    total_savings_end: float
    min_cash: float
    max_deficit: float
    total_deficit: float
    months_with_deficit: int
    first_deficit_month: int | None
    essential_shortfall: float
    remaining_debt: float
    total_coverage: float | None
    available_coverage: float | None
    initial_recovery: int | str
    reserve_recovery: int | str
    total_interest: float
    total_fees: float
    payoff_months: int | None
    prepaid: float


def summarize(result: SimulationResult) -> Summary:
    months = result.months
    last = months[-1]
    deficits = [m for m in months if m.deficit > EPS]
    return Summary(
        cash_end=last.ending_cash,
        total_savings_end=last.total_savings,
        min_cash=min(m.ending_cash for m in months),
        max_deficit=max((m.deficit for m in deficits), default=0.0),
        total_deficit=sum(m.deficit for m in deficits),
        months_with_deficit=len(deficits),
        first_deficit_month=deficits[0].month if deficits else None,
        essential_shortfall=sum(m.essential_shortfall for m in months),
        remaining_debt=last.debt_balance,
        total_coverage=calc.coverage(last.total_savings, result.reserve_target),
        available_coverage=calc.coverage(last.ending_cash, result.reserve_target),
        initial_recovery=initial_savings_recovery(result),
        reserve_recovery=reserve_recovery(result),
        total_interest=result.total_interest,
        total_fees=result.total_fees,
        payoff_months=max(result.payoff_months, default=None),
        prepaid=sum(m.prepayment for m in months),
    )
