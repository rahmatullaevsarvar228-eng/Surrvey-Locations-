"""Annuity loans: payment formula, validation, schedules and early repayment."""
from __future__ import annotations

from dataclasses import dataclass

from .models import Loan

MAX_MONTHS = 1200
# A leftover this small (in UZS, or as a share of the payment) is settled together
# with the current payment, so that a payment rounded by the bank does not create
# an extra month.
ROUNDING_UZS = 1000.0
ROUNDING_SHARE = 0.001


def monthly_rate(annual_rate_pct: float) -> float:
    return annual_rate_pct / 100 / 12


def annuity_payment(principal: float, annual_rate_pct: float, months: int) -> float:
    if months <= 0:
        raise ValueError("months must be positive")
    r = monthly_rate(annual_rate_pct)
    if r == 0:
        return principal / months
    growth = (1 + r) ** months
    return principal * r * growth / (growth - 1)


@dataclass(frozen=True)
class LoanIssue:
    code: str
    severity: str  # "error" blocks the run, "warning" needs confirmation, "info"
    value: float | None = None


def validate_loan(loan: Loan) -> list[LoanIssue]:
    issues: list[LoanIssue] = []
    if not loan.balance > 0:
        issues.append(LoanIssue("balance_not_positive", "error"))
    if loan.annual_rate < 0:
        issues.append(LoanIssue("negative_rate", "error"))
    if loan.remaining_months <= 0 or loan.remaining_months > MAX_MONTHS:
        issues.append(LoanIssue("bad_term", "error"))
    if not loan.monthly_payment > 0:
        issues.append(LoanIssue("payment_not_positive", "error"))
    if loan.prepayment_fee_pct < 0 or loan.prepayment_fee_fixed < 0:
        issues.append(LoanIssue("negative_fee", "error"))
    if issues:
        return issues

    interest = loan.balance * monthly_rate(loan.annual_rate)
    if loan.monthly_payment <= interest:
        return [LoanIssue("payment_below_interest", "error", interest)]

    if not amortize(loan).paid_off:
        return [LoanIssue("never_repaid", "error")]

    required = annuity_payment(loan.balance, loan.annual_rate, loan.remaining_months)
    months = amortize(loan).months
    if months > loan.remaining_months:
        issues.append(LoanIssue("term_too_short", "warning", required))
    elif months < loan.remaining_months and loan.monthly_payment > required * 1.01:
        issues.append(LoanIssue("repaid_early", "info", float(months)))
    return issues


@dataclass(frozen=True)
class Installment:
    month: int
    opening_balance: float
    interest: float
    principal: float
    payment: float
    closing_balance: float


def installment(balance: float, loan: Loan, month: int) -> Installment:
    """One mandatory monthly payment. The payment never exceeds what is owed."""
    interest = balance * monthly_rate(loan.annual_rate)
    due = balance + interest
    payment = min(loan.monthly_payment, due)
    tolerance = min(ROUNDING_UZS, loan.monthly_payment * ROUNDING_SHARE)
    if due - payment <= tolerance:
        payment = due
    closing = max(0.0, due - payment)
    return Installment(month, balance, interest, balance - closing, payment, closing)


@dataclass
class Schedule:
    rows: list[Installment]
    paid_off: bool

    @property
    def months(self) -> int:
        return len(self.rows)

    @property
    def total_interest(self) -> float:
        return float(sum(r.interest for r in self.rows))

    def balance_after(self, month: int) -> float:
        if not self.rows:
            return 0.0
        if month <= 0:
            return self.rows[0].opening_balance
        if month > len(self.rows):
            return 0.0 if self.paid_off else self.rows[-1].closing_balance
        return self.rows[month - 1].closing_balance


def amortize(loan: Loan, balance: float | None = None) -> Schedule:
    """Schedule from `balance` (default: current balance) until full repayment."""
    balance = loan.balance if balance is None else balance
    rows: list[Installment] = []
    while balance > 1e-6 and len(rows) < MAX_MONTHS:
        row = installment(balance, loan, len(rows) + 1)
        rows.append(row)
        if row.closing_balance >= row.opening_balance:  # not amortising
            break
        balance = row.closing_balance
    return Schedule(rows, paid_off=balance <= 1e-6)


def prepayment_fee(loan: Loan, amount: float) -> float:
    if amount <= 0:
        return 0.0
    return amount * loan.prepayment_fee_pct / 100 + loan.prepayment_fee_fixed


def plan_prepayment(loan: Loan, balance: float, cash: float) -> tuple[float, float]:
    """Largest early repayment affordable with `cash`, fee included.

    Returns (principal repaid, fee). Returns (0, 0) when nothing can be repaid or
    when the fee would be at least as large as the interest it saves.
    """
    if balance <= 0 or cash <= loan.prepayment_fee_fixed:
        return 0.0, 0.0
    amount = min(balance, (cash - loan.prepayment_fee_fixed)
                 / (1 + loan.prepayment_fee_pct / 100))
    if amount <= 0.01:
        return 0.0, 0.0
    fee = prepayment_fee(loan, amount)
    if fee > 0:
        saved = (amortize(loan, balance).total_interest
                 - amortize(loan, balance - amount).total_interest)
        if fee >= saved:
            return 0.0, 0.0
    return amount, fee
