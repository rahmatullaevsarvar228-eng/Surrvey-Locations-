"""Reserve First vs Debt Repayment First across the three scenarios."""
from __future__ import annotations

from dataclasses import dataclass

from . import calculations as calc
from .debt import amortize
from .metrics import Summary, summarize
from .models import Household, ShockParams, build_scenarios
from .simulation import (DEBT_FIRST, RESERVE_FIRST, SimulationResult, simulate)

STRATEGIES = (RESERVE_FIRST, DEBT_FIRST)


def default_cash_buffer(h: Household) -> float:
    """One month of essential expenses and mandatory loan payments."""
    return calc.reserve_base(h)


def contractual_interest(h: Household) -> float:
    """Interest until full repayment with mandatory payments only."""
    return sum(amortize(l).total_interest for l in h.loans)


@dataclass
class StrategyOutcome:
    scenario_code: str
    strategy: str
    result: SimulationResult
    summary: Summary
    interest_saved: float  # versus mandatory payments only

    @property
    def net_saving(self) -> float:
        return self.interest_saved - self.summary.total_fees


def compare_strategies(h: Household, shock: ShockParams,
                       cash_buffer: float | None = None) -> list[StrategyOutcome]:
    if cash_buffer is None:
        cash_buffer = default_cash_buffer(h)
    baseline = contractual_interest(h)
    outcomes = []
    for scenario in build_scenarios(shock):
        for strategy in STRATEGIES:
            result = simulate(h, scenario, strategy, cash_buffer)
            summary = summarize(result)
            outcomes.append(StrategyOutcome(
                scenario.code, strategy, result, summary,
                baseline - summary.total_interest))
    return outcomes


def run_scenarios(h: Household, shock: ShockParams) -> list[tuple[SimulationResult, Summary]]:
    """The three scenarios without early repayment."""
    out = []
    for scenario in build_scenarios(shock):
        result = simulate(h, scenario)
        out.append((result, summarize(result)))
    return out
