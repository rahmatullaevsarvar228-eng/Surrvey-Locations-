import pytest
from conftest import M, household, loan

from core.debt import (amortize, annuity_payment, plan_prepayment,
                       validate_loan)
from core.models import Loan, ShockParams, build_scenarios
from core.simulation import DEBT_FIRST, simulate


def test_annuity_matches_hand_calculation():
    """12,000,000 at 24% for 12 months (r = 2%).

    1.02^12 = 1.2682417946; payment = 240,000 x 1.2682417946 / 0.2682417946
    = 1,134,715.16. Month 1: interest 240,000, principal 894,715.16.
    Month 2: interest 222,105.70, principal 912,609.46.
    """
    payment = annuity_payment(12 * M, 24, 12)
    assert payment == pytest.approx(1_134_715.16, abs=0.01)
    rows = amortize(loan()).rows
    assert rows[0].interest == pytest.approx(240_000)
    assert rows[0].principal == pytest.approx(894_715.16, abs=0.01)
    assert rows[0].closing_balance == pytest.approx(11_105_284.84, abs=0.01)
    assert rows[1].interest == pytest.approx(222_105.70, abs=0.01)
    assert rows[1].principal == pytest.approx(912_609.46, abs=0.01)
    assert len(rows) == 12
    assert rows[-1].closing_balance == 0
    schedule = amortize(loan())
    assert schedule.total_interest == pytest.approx(payment * 12 - 12 * M, abs=0.1)
    assert sum(r.principal for r in rows) == pytest.approx(12 * M)


def test_every_row_is_consistent():
    for row in amortize(loan(balance=250 * M, rate=27, months=60)).rows:
        assert row.interest == pytest.approx(row.opening_balance * 0.27 / 12)
        assert row.payment == pytest.approx(row.interest + row.principal)
        assert 0 <= row.closing_balance < row.opening_balance


def test_zero_rate():
    l = loan(balance=12 * M, rate=0, months=12)
    assert l.monthly_payment == M
    s = amortize(l)
    assert s.months == 12 and s.total_interest == 0


def test_rounded_bank_payment_keeps_term():
    l = loan(payment=1_134_715)
    assert validate_loan(l) == []
    assert amortize(l).months == 12


@pytest.mark.parametrize("change,code", [
    ({"payment": 200_000}, "payment_below_interest"),
    ({"payment": 240_000}, "payment_below_interest"),
    ({"payment": 0}, "payment_not_positive"),
])
def test_invalid_payment(change, code):
    issues = validate_loan(loan(**change))
    assert [(i.code, i.severity) for i in issues] == [(code, "error")]


def test_invalid_fields():
    codes = {i.code for i in validate_loan(Loan("x", 0, -1, 10, 0))}
    assert codes == {"balance_not_positive", "negative_rate", "bad_term"}


def test_payment_too_small_for_term_is_a_warning():
    issue, = validate_loan(loan(payment=800_000))
    assert (issue.code, issue.severity) == ("term_too_short", "warning")
    assert issue.value == pytest.approx(1_134_715.16, abs=0.01)


def test_payment_above_annuity_is_informational():
    issue, = validate_loan(loan(payment=2 * M))
    assert (issue.code, issue.severity) == ("repaid_early", "info")


def test_validation_does_not_change_values():
    l = loan(payment=800_000)
    validate_loan(l)
    assert l.monthly_payment == 800_000


def test_prepayment_shortens_term_and_saves_interest():
    l = loan(balance=50 * M, rate=24, months=36)
    contractual = amortize(l)
    h = household(essential=5 * M, loans=[l])
    r = simulate(h, build_scenarios(ShockParams())[0], DEBT_FIRST)
    assert r.total_interest < contractual.total_interest
    assert r.payoff_months[0] < 36
    assert all(m.debt_balance >= 0 and m.debt_payment >= 0 for m in r.months)
    # month 1: payment as scheduled, the whole remaining surplus repays principal
    surplus = 5 * M - l.monthly_payment
    assert r.months[0].prepayment == pytest.approx(surplus)
    assert r.months[0].debt_balance == pytest.approx(
        contractual.rows[0].closing_balance - surplus)
    assert r.months[1].interest == pytest.approx(r.months[0].debt_balance * 0.02)


def test_prepayment_fees_are_paid_from_the_same_cash():
    l = loan(balance=50 * M, rate=24, months=36,
             prepayment_fee_pct=2, prepayment_fee_fixed=10_000)
    amount, fee = plan_prepayment(l, 50 * M, 1_030_000)
    assert amount == pytest.approx(M)
    assert fee == pytest.approx(30_000)


def test_no_prepayment_when_fee_exceeds_saving():
    l = loan(balance=10 * M, rate=1, months=12, prepayment_fee_pct=10)
    assert plan_prepayment(l, 10 * M, 5 * M) == (0.0, 0.0)
    zero = loan(rate=0, prepayment_fee_fixed=1000)
    assert plan_prepayment(zero, 12 * M, 5 * M) == (0.0, 0.0)


def test_prepayment_never_exceeds_balance():
    assert plan_prepayment(loan(), M, 50 * M) == (M, 0)
