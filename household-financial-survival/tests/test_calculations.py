import pytest
from conftest import M, household, loan

from core import calculations as calc


def test_spec_reserve_table():
    """Section 5.2: 7M essentials + 3M payments, 20M available + 10M protected."""
    h = household(essential=7 * M, available=20 * M, protected=10 * M,
                  loans=[loan(balance=30 * M, rate=0, months=10)])
    target = calc.reserve_target(h)
    assert target == 30 * M
    assert calc.coverage(calc.total_savings(h), target) == 1.0
    assert calc.coverage(h.available_savings, target) == pytest.approx(2 / 3)
    assert calc.reserve_in_months(h) == 2.0


def test_custom_reserve_months():
    assert calc.reserve_target(household(essential=5 * M, reserve_months=6)) == 30 * M


def test_irregular_income_only_when_included():
    h = household(irregular_income=2 * M)
    assert calc.total_income(h) == 10 * M
    h.include_irregular = True
    assert calc.total_income(h) == 12 * M


def test_expense_totals_and_cash_flow():
    h = household(essential=6 * M, discretionary=1 * M,
                  loans=[loan(balance=12 * M, rate=0, months=12)])
    assert calc.total_expenses(h) == 7 * M
    assert calc.mandatory_debt_payments(h) == 1 * M
    assert calc.monthly_cash_flow(h) == 2 * M
    assert calc.debt_burden(h) == pytest.approx(10.0)


def test_not_available_values():
    h = household(income=0, essential=0)
    assert calc.debt_burden(h) is None
    assert calc.reserve_in_months(h) is None
    assert calc.coverage(1, calc.reserve_target(h)) is None
