"""Number formatting and the label/value rows shared by screens and reports."""
from __future__ import annotations

from core import metrics
from core.metrics import Summary


def money(value: float) -> str:
    text = f"{round(value):,}".replace(",", " ")
    return "0" if text == "-0" else text


def percent(share: float | None, tr) -> str:
    return tr("na") if share is None else f"{share * 100:.0f}%"


def recovery(value, tr, base: bool) -> str:
    """`base` is True when the scenario has no shock to count from."""
    if isinstance(value, str):
        return tr(f"rec_{value}")
    if value == 0:
        return tr("rec_already_base" if base else "rec_already")
    return tr("rec_months_base" if base else "rec_months", value=value)


def summary_rows(s: Summary, tr) -> list[tuple[str, float | int | str]]:
    base = s.initial_recovery == metrics.NO_SHOCK
    return [
        (tr("cash_end"), round(s.cash_end)),
        (tr("savings_end"), round(s.total_savings_end)),
        (tr("min_cash"), round(s.min_cash)),
        (tr("max_deficit"), round(s.max_deficit)),
        (tr("total_deficit"), round(s.total_deficit)),
        (tr("months_deficit"), s.months_with_deficit),
        (tr("first_deficit"), s.first_deficit_month or tr("none")),
        (tr("remaining_debt"), round(s.remaining_debt)),
        (tr("initial_recovery"), recovery(s.initial_recovery, tr, base)),
        (tr("reserve_recovery"), recovery(s.reserve_recovery, tr, base)),
        (tr("coverage_end"), percent(s.total_coverage, tr)),
        (tr("avail_coverage_end"), percent(s.available_coverage, tr)),
    ]


def strategy_rows(o, tr) -> list[tuple[str, float | int | str]]:
    s = o.summary
    return [
        (tr("total_interest"), round(s.total_interest)),
        (tr("interest_saved"), round(o.interest_saved)),
        (tr("fees_paid"), round(s.total_fees)),
        (tr("net_saving"), round(o.net_saving)),
        (tr("prepaid"), round(s.prepaid)),
        (tr("min_cash"), round(s.min_cash)),
        (tr("max_deficit"), round(s.max_deficit)),
        (tr("months_deficit"), s.months_with_deficit),
        (tr("remaining_debt"), round(s.remaining_debt)),
        (tr("savings_end"), round(s.total_savings_end)),
        (tr("coverage_end"), percent(s.total_coverage, tr)),
        (tr("payoff_period"), s.payoff_months if s.payoff_months is not None else tr("none")),
    ]


def display(value) -> str:
    if isinstance(value, (int, float)):
        return money(value)
    return str(value)


def scenario_description(code: str, shock, tr) -> str:
    return tr(f"scn_{code}_desc", drop=f"{shock.income_drop_pct:g}",
              months=shock.income_drop_months,
              up=f"{shock.expense_increase_pct:g}",
              start=shock.expense_start_month,
              duration=shock.expense_duration_months)


def month_rows(result, tr) -> list[dict]:
    keys = [("month", "month"), ("col_income", "income"),
            ("col_essential", "essential"), ("col_discretionary", "discretionary"),
            ("col_debt", "debt_payment"), ("col_interest", "interest"),
            ("col_flow", "cash_flow"), ("col_begin", "beginning_cash"),
            ("col_prepay", "prepayment"), ("col_fees", "fees"),
            ("col_end", "ending_cash"), ("col_deficit", "deficit"),
            ("col_total_savings", "total_savings"),
            ("col_debt_balance", "debt_balance")]
    return [{tr(k): round(getattr(m, a)) for k, a in keys} for m in result.months]


def loan_name(loan, index: int, tr) -> str:
    return loan.name.strip() or f"{tr('loan')} {index + 1}"


def insights(h, results, tr) -> list[str]:
    """Sentences built only from calculated values."""
    from core import calculations as calc

    out: list[str] = []
    months = calc.reserve_in_months(h)
    if months is not None:
        out.append(tr("ins_months", v=f"{months:.1f}"))
    flow = calc.monthly_cash_flow(h)
    if flow < 0:
        out.append(tr("ins_negative_flow", v=money(-flow)))

    base_end = results[0][1].cash_end
    any_deficit = False
    for result, s in results:
        code = result.scenario.code
        if s.months_with_deficit:
            any_deficit = True
            out.append(tr("ins_deficit", s=code, m=s.first_deficit_month,
                          v=money(s.total_deficit)))
            if s.essential_shortfall > 0.5:
                out.append(tr("ins_essential", s=code, v=money(s.essential_shortfall)))
        elif s.min_cash < result.initial_cash - 0.5:
            out.append(tr("ins_drawdown", s=code, v=money(s.min_cash)))
        if code != "A" and base_end - s.cash_end > 0.5:
            out.append(tr("ins_gap", s=code, v=money(base_end - s.cash_end)))
    if not any_deficit:
        out.append(tr("ins_no_deficit"))

    target = calc.reserve_target(h)
    if target > 0:
        if calc.total_savings(h) < target:
            out.append(tr("ins_not_reached"))
        elif h.available_savings < target:
            out.append(tr("ins_reached_protected", v=money(h.available_savings)))
        else:
            out.append(tr("ins_reached"))
    if h.loans:
        out.append(tr("ins_prepay"))
    return out
