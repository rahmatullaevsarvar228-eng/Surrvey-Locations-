"""Turns one request into every number the interface shows. Keeps nothing."""
from __future__ import annotations

from dataclasses import asdict

from core import calculations as calc
from core.debt import annuity_payment, amortize, validate_loan
from core.models import HORIZON_MONTHS, Expense, Household, Loan, ShockParams
from core.simulation import DEBT_FIRST, RESERVE_FIRST
from core.strategies import compare_strategies, default_cash_buffer, run_scenarios
from shared import formatting as fmt
from shared.i18n import translate


def translator(lang: str):
    return lambda key, **kw: translate(lang, key, **kw)


def to_household(data) -> Household:
    """`data` is a validated api.Payload.household."""
    return Household(
        main_income=data.main_income, additional_income=data.additional_income,
        other_income=data.other_income, irregular_income=data.irregular_income,
        include_irregular=data.include_irregular,
        expenses=[Expense(e.name, e.amount, e.essential) for e in data.expenses],
        available_savings=data.available_savings,
        protected_savings=data.protected_savings,
        loans=[Loan(**l.model_dump(exclude={"confirmed"})) for l in data.loans],
        reserve_months=data.reserve_months)


def _issue_text(issue, tr) -> str:
    value = ""
    if issue.value is not None:
        value = (str(int(issue.value)) if issue.code == "repaid_early"
                 else fmt.money(issue.value))
    return tr(f"issue_{issue.code}", value=value)


def loan_reports(h: Household, confirmed: list[bool], tr):
    """Per-loan checks and full schedules, plus the names that block the run."""
    reports, blocked = [], []
    for i, (loan, ok) in enumerate(zip(h.loans, confirmed)):
        issues = validate_loan(loan)
        severities = {x.severity for x in issues}
        name = fmt.loan_name(loan, i, tr)
        if "error" in severities or ("warning" in severities and not ok):
            blocked.append(name)
        report = {"name": name, "computed_payment": None, "schedule": None,
                  "issues": [{"severity": x.severity, "text": _issue_text(x, tr)}
                             for x in issues]}
        if loan.balance > 0 and 0 < loan.remaining_months <= 1200:
            report["computed_payment"] = round(annuity_payment(
                loan.balance, loan.annual_rate, loan.remaining_months))
        if "error" not in severities:
            s = amortize(loan)
            report["schedule"] = {
                "total_interest": s.total_interest,
                "balance_12": s.balance_after(HORIZON_MONTHS),
                "months": s.months,
                "rows": [asdict(r) for r in s.rows]}
        reports.append(report)
    return reports, blocked


def totals(h: Household) -> dict:
    target = calc.reserve_target(h)
    return {
        "income": calc.total_income(h),
        "essential": calc.essential_expenses(h),
        "discretionary": calc.discretionary_expenses(h),
        "expenses": calc.total_expenses(h),
        "debt_payments": calc.mandatory_debt_payments(h),
        "cash_flow": calc.monthly_cash_flow(h),
        "debt": calc.total_debt(h),
        "debt_burden": calc.debt_burden(h),
        "savings": calc.total_savings(h),
        "reserve_target": target,
        "total_coverage": calc.coverage(calc.total_savings(h), target),
        "available_coverage": calc.coverage(h.available_savings, target),
        "reserve_in_months": calc.reserve_in_months(h),
        "default_buffer": default_cash_buffer(h),
    }


def _table(columns, rows_for) -> list[list[str]]:
    built = [rows_for(c) for c in columns]
    return [[built[0][i][0]] + [fmt.display(c[i][1]) for c in built]
            for i in range(len(built[0]))]


def _series(result, opening_debt: float) -> dict:
    """Values for months 0..12."""
    return {
        "cash": [result.initial_cash] + [m.ending_cash for m in result.months],
        "total_savings": [result.initial_total_savings]
        + [m.total_savings for m in result.months],
        "debt": [opening_debt] + [m.debt_balance for m in result.months],
    }


def analyze(h: Household, shock: ShockParams, buffer: float, confirmed: list[bool],
            lang: str) -> dict:
    tr = translator(lang)
    loans, blocked = loan_reports(h, confirmed, tr)
    empty = not (h.main_income or h.additional_income or h.other_income
                 or any(e.amount for e in h.expenses) or h.loans)
    out = {
        "totals": totals(h), "loans": loans, "blocked": blocked, "empty": empty,
        "scenario_info": [{"code": c, "name": tr(f"scn_{c}"),
                           "description": fmt.scenario_description(c, shock, tr)}
                          for c in "ABC"],
        "results": None,
    }
    if empty or blocked:
        return out

    runs = run_scenarios(h, shock)
    scenarios = []
    for result, summary in runs:
        scenarios.append({
            "code": result.scenario.code,
            "summary": asdict(summary),
            "months": [asdict(m) for m in result.months],
            "series": _series(result, calc.total_debt(h)),
            "reserve_target": result.reserve_target,
            "initial_cash": result.initial_cash,
        })

    outcomes = compare_strategies(h, shock, buffer)
    strategies = {}
    for code in "ABC":
        pair = [o for o in outcomes if o.scenario_code == code]
        strategies[code] = {
            "rows": _table(pair, lambda o: fmt.strategy_rows(o, tr)),
            "runs": [{"strategy": o.strategy, "series": _series(o.result, calc.total_debt(h)),
                      "loan_balances": [m.loan_balances for m in o.result.months]}
                     for o in pair],
        }

    out["results"] = {
        "scenarios": scenarios,
        "overview": _table([s for _, s in runs], lambda s: fmt.summary_rows(s, tr)),
        "insights": fmt.insights(h, runs, tr),
        "strategies": strategies,
        "tradeoffs": tradeoffs(outcomes, tr),
        "strategy_names": [tr(RESERVE_FIRST), tr(DEBT_FIRST)],
    }
    return out


def tradeoffs(outcomes, tr) -> list[str]:
    out = []
    for code in "ABC":
        a, b = [o for o in outcomes if o.scenario_code == code]
        if a.summary.prepaid <= 0 and b.summary.prepaid <= 0:
            out.append(tr("to_none", s=code))
            continue
        saving = b.net_saving - a.net_saving
        if saving > 0.5:
            out.append(tr("to_interest", s=code, v=fmt.money(saving)))
        liquidity = a.summary.cash_end - b.summary.cash_end
        if liquidity > 0.5:
            out.append(tr("to_liquidity", s=code, v=fmt.money(liquidity)))
        out.append(tr("to_deficit", s=code, a=a.summary.months_with_deficit,
                      b=b.summary.months_with_deficit))
        out.append(tr("to_reserve", s=code,
                      a=fmt.percent(a.summary.total_coverage, tr),
                      b=fmt.percent(b.summary.total_coverage, tr)))
    return out
