import pytest
from conftest import M, household, loan

from core.models import ShockParams, build_scenarios
from core.simulation import DEBT_FIRST, RESERVE_FIRST, pay_order, simulate
from core.strategies import compare_strategies, contractual_interest

BASE = build_scenarios(ShockParams())[0]


def two_loans():
    return [loan(balance=20 * M, rate=18, months=24, name="low"),
            loan(balance=30 * M, rate=30, months=36, name="high")]


def test_highest_rate_then_smallest_balance():
    loans = [loan(rate=20), loan(rate=30), loan(rate=30), loan(rate=10)]
    assert pay_order(loans, [5, 9, 4, 1]) == [2, 1, 0, 3]
    assert pay_order(loans, [0, 9, 0, 1]) == [1, 3]


def test_multiple_loans_extra_goes_to_highest_rate():
    h = household(essential=4 * M, loans=two_loans())
    r = simulate(h, BASE, DEBT_FIRST)
    low, high = h.loans
    assert r.months[0].loan_balances[0] == pytest.approx(
        20 * M - (low.monthly_payment - 20 * M * 0.015))
    assert r.months[0].loan_balances[1] < 30 * M - high.monthly_payment


def test_reserve_first_waits_for_target():
    h = household(essential=5 * M, available=4 * M, loans=two_loans())
    r = simulate(h, BASE, RESERVE_FIRST)
    target = r.reserve_target
    first = next(m for m in r.months if m.prepayment > 0)
    assert first.month > 1
    for m in r.months:
        if m.month < first.month:
            assert m.prepayment == 0 and m.total_savings < target
        else:
            assert m.total_savings == pytest.approx(target)


def test_reserve_first_does_not_drain_existing_savings():
    h = household(essential=5 * M, available=100 * M, loans=two_loans())
    r = simulate(h, BASE, RESERVE_FIRST)
    assert min(m.ending_cash for m in r.months) >= 100 * M


def test_debt_first_keeps_buffer_and_protected():
    h = household(essential=5 * M, available=15 * M, protected=7 * M,
                  loans=two_loans())
    r = simulate(h, BASE, DEBT_FIRST, cash_buffer=3 * M)
    assert r.months[0].ending_cash == pytest.approx(3 * M)
    assert all(m.total_savings - m.ending_cash == pytest.approx(7 * M)
               for m in r.months)


def test_no_free_cash_no_prepayment():
    h = household(income=5 * M, essential=5 * M, loans=two_loans())
    for strategy in (RESERVE_FIRST, DEBT_FIRST):
        assert all(m.prepayment == 0 for m in simulate(h, BASE, strategy).months)


def test_strategy_comparison_covers_all_scenarios():
    h = household(essential=5 * M, available=15 * M, loans=two_loans())
    out = compare_strategies(h, ShockParams())
    assert [(o.scenario_code, o.strategy) for o in out] == [
        (c, s) for c in "ABC" for s in (RESERVE_FIRST, DEBT_FIRST)]
    reserve, debt = out[0], out[1]
    assert debt.interest_saved > reserve.interest_saved >= 0
    assert debt.summary.cash_end < reserve.summary.cash_end
    assert debt.summary.remaining_debt < reserve.summary.remaining_debt
    assert debt.summary.payoff_months <= reserve.summary.payoff_months
    assert contractual_interest(h) - debt.summary.total_interest == pytest.approx(
        debt.interest_saved)


def test_aggressive_repayment_can_create_deficit():
    h = household(essential=7 * M, available=10 * M, loans=two_loans())
    out = {(o.scenario_code, o.strategy): o.summary
           for o in compare_strategies(h, ShockParams(income_drop_pct=40), 0)}
    assert (out["B", DEBT_FIRST].months_with_deficit
            >= out["B", RESERVE_FIRST].months_with_deficit)
    assert out["B", DEBT_FIRST].min_cash == 0


def test_no_loans_strategies_are_identical():
    out = compare_strategies(household(available=M), ShockParams())
    assert out[0].result.months == out[1].result.months
    assert out[0].summary.payoff_months is None
