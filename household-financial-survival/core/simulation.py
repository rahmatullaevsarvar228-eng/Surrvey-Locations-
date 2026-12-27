"""Deterministic month-by-month simulation.

Order inside a month:
1. income arrives, expenses and mandatory loan payments are paid;
2. a shortfall is taken from available savings; what savings cannot cover is
   recorded as an uncovered deficit (no new loan is created and the amount is not
   carried into the next month);
3. if a strategy allows it, part of the free cash repays debt early.
Protected savings are never touched.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import calculations as calc
from .debt import amortize, installment, plan_prepayment
from .models import HORIZON_MONTHS, Household, Scenario

RESERVE_FIRST = "reserve_first"
DEBT_FIRST = "debt_first"


@dataclass
class MonthRecord:
    month: int
    income: float
    essential: float
    discretionary: float
    debt_payment: float
    interest: float
    cash_flow: float
    beginning_cash: float
    prepayment: float
    fees: float
    ending_cash: float
    deficit: float
    essential_shortfall: float  # part of the deficit hitting essentials or loans
    total_savings: float
    debt_balance: float
    loan_balances: list[float] = field(default_factory=list)


@dataclass
class SimulationResult:
    scenario: Scenario
    strategy: str | None
    initial_cash: float
    initial_total_savings: float
    reserve_target: float
    months: list[MonthRecord]
    total_interest: float  # until every loan is fully repaid
    total_fees: float
    payoff_months: list[int]  # per loan, counted from today


def pay_order(loans, balances) -> list[int]:
    """Highest rate first; equal rates: smallest outstanding balance first."""
    return sorted((i for i in range(len(loans)) if balances[i] > 0),
                  key=lambda i: (-loans[i].annual_rate, balances[i]))


def simulate(h: Household, scenario: Scenario, strategy: str | None = None,
             cash_buffer: float = 0.0,
             horizon: int = HORIZON_MONTHS) -> SimulationResult:
    """Run one scenario.

    strategy=None keeps every surplus as savings (no early repayment).
    RESERVE_FIRST repays early only out of the current month's surplus and only
    the part by which total savings exceed the reserve target.
    DEBT_FIRST repays early with all available cash above `cash_buffer`.
    """
    base_income = calc.total_income(h)
    base_essential = calc.essential_expenses(h)
    base_discretionary = calc.discretionary_expenses(h)
    target = calc.reserve_target(h)
    protected = float(h.protected_savings)

    cash = float(h.available_savings)
    balances = [float(l.balance) for l in h.loans]
    payoff = [0] * len(h.loans)
    total_interest = total_fees = 0.0
    records: list[MonthRecord] = []

    for month in range(1, horizon + 1):
        income = base_income * scenario.income_factor(month)
        essential = base_essential * scenario.expense_factor(month)
        discretionary = base_discretionary * scenario.expense_factor(month)

        payments = interest = 0.0
        for i, loan in enumerate(h.loans):
            if balances[i] <= 0:
                continue
            row = installment(balances[i], loan, month)
            balances[i] = row.closing_balance
            payments += row.payment
            interest += row.interest
            if balances[i] <= 0:
                payoff[i] = month

        flow = income - essential - discretionary - payments
        beginning = cash
        cash = beginning + flow
        deficit = 0.0
        if cash < 0:
            deficit, cash = -cash, 0.0
        essential_shortfall = max(0.0, deficit - discretionary)

        free = 0.0
        if strategy == DEBT_FIRST:
            free = max(0.0, cash - cash_buffer)
        elif strategy == RESERVE_FIRST:
            free = max(0.0, min(flow, cash + protected - target, cash))

        prepaid = fees = 0.0
        if free > 0:
            for i in pay_order(h.loans, balances):
                amount, fee = plan_prepayment(h.loans[i], balances[i], free)
                if amount <= 0:
                    continue
                balances[i] -= amount
                if balances[i] <= 0.01:
                    balances[i] = 0.0
                    payoff[i] = month
                free -= amount + fee
                cash = max(0.0, cash - amount - fee)
                prepaid += amount
                fees += fee

        total_interest += interest
        total_fees += fees
        records.append(MonthRecord(
            month, income, essential, discretionary, payments, interest, flow,
            beginning, prepaid, fees, cash, deficit, essential_shortfall,
            cash + protected, sum(balances), list(balances)))

    # After the horizon only the contractual payments continue.
    for i, loan in enumerate(h.loans):
        if balances[i] > 0:
            rest = amortize(loan, balances[i])
            total_interest += rest.total_interest
            payoff[i] = horizon + rest.months

    return SimulationResult(
        scenario, strategy, float(h.available_savings), calc.total_savings(h),
        target, records, total_interest, total_fees, payoff)
