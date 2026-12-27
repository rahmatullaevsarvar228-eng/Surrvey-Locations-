import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.models import Expense, Household, Loan  # noqa: E402

M = 1_000_000


def household(income=10 * M, essential=8 * M, discretionary=0.0, available=0.0,
              protected=0.0, loans=None, **kw):
    expenses = [Expense("Essential", essential, True),
                Expense("Fun", discretionary, False)]
    return Household(main_income=income, expenses=expenses,
                     available_savings=available, protected_savings=protected,
                     loans=loans or [], **kw)


def loan(balance=12 * M, rate=24.0, months=12, payment=None, **kw):
    from core.debt import annuity_payment
    if payment is None:
        payment = annuity_payment(balance, rate, months)
    return Loan(kw.pop("name", "Loan"), balance, rate, payment, months, **kw)
