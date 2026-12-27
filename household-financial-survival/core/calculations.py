"""Monthly totals and reserve / debt ratios. No interface code here."""
from __future__ import annotations

from .models import Household


def total_income(h: Household) -> float:
    total = h.main_income + h.additional_income + h.other_income
    if h.include_irregular:
        total += h.irregular_income
    return float(total)


def essential_expenses(h: Household) -> float:
    return float(sum(e.amount for e in h.expenses if e.essential))


def discretionary_expenses(h: Household) -> float:
    return float(sum(e.amount for e in h.expenses if not e.essential))


def total_expenses(h: Household) -> float:
    return essential_expenses(h) + discretionary_expenses(h)


def mandatory_debt_payments(h: Household) -> float:
    """Payments due in the first month (the last payment of a loan may be smaller)."""
    return float(sum(min(l.monthly_payment, l.balance * (1 + l.annual_rate / 1200))
                     for l in h.loans))


def monthly_cash_flow(h: Household) -> float:
    return total_income(h) - total_expenses(h) - mandatory_debt_payments(h)


def total_debt(h: Household) -> float:
    return float(sum(l.balance for l in h.loans))


def total_savings(h: Household) -> float:
    return float(h.available_savings + h.protected_savings)


def reserve_base(h: Household) -> float:
    return essential_expenses(h) + mandatory_debt_payments(h)


def reserve_target(h: Household) -> float:
    return h.reserve_months * reserve_base(h)


def coverage(amount: float, target: float) -> float | None:
    """Share of the target covered (1.0 = 100%), or None if there is no target."""
    return amount / target if target > 0 else None


def reserve_in_months(h: Household) -> float | None:
    """Uses available savings only."""
    base = reserve_base(h)
    return h.available_savings / base if base > 0 else None


def debt_burden(h: Household) -> float | None:
    """Mandatory payments as a percentage of income, or None if income is zero."""
    income = total_income(h)
    return mandatory_debt_payments(h) / income * 100 if income > 0 else None
