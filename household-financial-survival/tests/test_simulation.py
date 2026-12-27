import pytest
from conftest import M, household, loan

from core.metrics import (NO_DRAWDOWN, NO_SHOCK, NOT_RECOVERED, summarize)
from core.models import ShockParams, build_scenarios
from core.simulation import simulate
from core.strategies import run_scenarios


def run(h, shock=ShockParams()):
    return {r.scenario.code: (r, s) for r, s in run_scenarios(h, shock)}


def test_reference_example_1():
    out = run(household(available=20 * M))
    a, a_sum = out["A"]
    assert [m.cash_flow for m in a.months] == [2 * M] * 12
    assert a.initial_cash == 20 * M
    assert a_sum.cash_end == 44 * M
    assert a_sum.initial_recovery == NO_SHOCK

    b, b_sum = out["B"]
    assert [m.income for m in b.months[:3]] == [8 * M, 8 * M, 10 * M]
    assert [m.cash_flow for m in b.months] == [0, 0] + [2 * M] * 10
    assert b.months[1].ending_cash == 20 * M
    assert b_sum.cash_end == 40 * M
    assert a_sum.cash_end - b_sum.cash_end == 4 * M
    assert b_sum.months_with_deficit == 0
    assert b_sum.initial_recovery == NO_DRAWDOWN


def test_reference_example_2_protected_savings_untouched():
    h = household(essential=9 * M, available=1 * M, protected=5 * M)
    out = run(h)
    a, _ = out["A"]
    assert a.months[0].cash_flow == 1 * M
    b, s = out["B"]
    assert b.months[0].income == 8 * M
    assert b.months[0].cash_flow == -1 * M
    assert b.months[0].ending_cash == 0 and b.months[0].deficit == 0
    assert b.months[1].deficit == 1 * M
    assert all(m.total_savings - m.ending_cash == 5 * M for m in b.months)
    assert h.protected_savings == 5 * M
    assert (s.months_with_deficit, s.first_deficit_month) == (1, 2)
    assert (s.max_deficit, s.total_deficit) == (1 * M, 1 * M)
    assert s.essential_shortfall == 1 * M
    assert s.cash_end == 10 * M  # the uncovered amount is not carried forward
    assert s.initial_recovery == 1  # back to 1M one month after the shock


@pytest.mark.parametrize("essential,expected_end", [
    (8 * M, 29 * M),  # surplus: savings grow
    (10 * M, 5 * M),  # balanced: unchanged
    (10.25 * M, 2 * M),  # shortfall: savings shrink
])
def test_savings_direction(essential, expected_end):
    _, s = run(household(essential=essential, available=5 * M))["A"]
    assert s.cash_end == expected_end


def test_zero_savings_and_zero_income():
    _, s = run(household(income=0, essential=3 * M))["A"]
    assert s.cash_end == 0
    assert s.months_with_deficit == 12
    assert s.total_deficit == 36 * M


def test_not_recovered_within_horizon():
    h = household(essential=9.9 * M, available=20 * M)
    _, s = run(h, ShockParams(income_drop_pct=50))["B"]
    assert s.initial_recovery == NOT_RECOVERED
    assert s.reserve_recovery == NOT_RECOVERED  # target 29.7M


def test_recovery_months():
    # -2M in months 1-2 and +... : 10M income, 7M costs, 50% drop for 2 months.
    h = household(essential=7 * M, available=10 * M)
    _, s = run(h, ShockParams(income_drop_pct=50))["B"]
    assert s.min_cash == 6 * M
    assert s.initial_recovery == 2  # 6M + 3M + 3M >= 10M in month 4
    assert s.reserve_recovery == 5  # target 21M: 6M + 5 x 3M = 21M in month 7


def test_reserve_target_reached_and_not_reached():
    _, s = run(household(essential=8 * M, available=20 * M))["A"]
    assert s.reserve_recovery == 2  # 24M target, 20 + 2 + 2
    assert s.total_coverage == pytest.approx(44 / 24)
    _, s = run(household(essential=9.9 * M))["A"]
    assert s.reserve_recovery == NOT_RECOVERED


def test_shock_parameters_change_results():
    shock = ShockParams(income_drop_pct=40, income_drop_months=3,
                        expense_increase_pct=25, expense_start_month=4,
                        expense_duration_months=2)
    a, b, c = (simulate(household(), sc) for sc in build_scenarios(shock))
    assert [m.income for m in b.months[:4]] == [6 * M] * 3 + [10 * M]
    assert [m.essential for m in c.months[2:6]] == [8 * M, 10 * M, 10 * M, 8 * M]
    assert all(m.essential == 8 * M for m in b.months)


def test_default_combined_shock_and_scenario_order():
    h = household(essential=6 * M, discretionary=2 * M, available=20 * M,
                  loans=[loan(balance=10 * M, rate=0, months=20)])
    out = run(h)
    c = out["C"][0]
    assert all(m.essential == pytest.approx(6.6 * M) for m in c.months)
    assert all(m.discretionary == pytest.approx(2.2 * M) for m in c.months)
    assert all(m.debt_payment == 0.5 * M for m in c.months)  # not inflated
    ends = [out[k][1].cash_end for k in "ABC"]
    assert ends[0] > ends[1] > ends[2]


def test_finished_loan_stops_payments():
    h = household(loans=[loan(balance=3 * M, rate=0, months=3)])
    r = simulate(h, build_scenarios(ShockParams())[0])
    assert [m.debt_payment for m in r.months[:4]] == [M, M, M, 0]
    assert summarize(r).remaining_debt == 0
