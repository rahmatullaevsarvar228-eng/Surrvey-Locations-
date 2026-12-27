"""Plain data structures shared by the calculation engine and the interface."""
from __future__ import annotations

from dataclasses import dataclass, field

HORIZON_MONTHS = 12


@dataclass
class Expense:
    name: str
    amount: float
    essential: bool = True


@dataclass
class Loan:
    name: str
    balance: float
    annual_rate: float  # percent per year, e.g. 24.0
    monthly_payment: float
    remaining_months: int
    original_amount: float | None = None
    next_payment_date: str | None = None
    prepayment_fee_pct: float = 0.0  # percent of the prepaid principal
    prepayment_fee_fixed: float = 0.0  # fixed amount per early repayment


@dataclass
class Household:
    main_income: float = 0.0
    additional_income: float = 0.0
    other_income: float = 0.0
    irregular_income: float = 0.0
    include_irregular: bool = False
    expenses: list[Expense] = field(default_factory=list)
    available_savings: float = 0.0
    protected_savings: float = 0.0
    loans: list[Loan] = field(default_factory=list)
    reserve_months: float = 3.0


@dataclass(frozen=True)
class ShockParams:
    income_drop_pct: float = 20.0
    income_drop_months: int = 2
    expense_increase_pct: float = 10.0
    expense_start_month: int = 1
    expense_duration_months: int = 12


@dataclass(frozen=True)
class Scenario:
    code: str  # "A", "B" or "C"
    income_drop_pct: float = 0.0
    income_drop_months: int = 0
    expense_increase_pct: float = 0.0
    expense_start_month: int = 1
    expense_duration_months: int = 0

    def income_factor(self, month: int) -> float:
        if 1 <= month <= self.income_drop_months:
            return 1 - self.income_drop_pct / 100
        return 1.0

    def expense_factor(self, month: int) -> float:
        end = self.expense_start_month + self.expense_duration_months
        if self.expense_start_month <= month < end:
            return 1 + self.expense_increase_pct / 100
        return 1.0

    @property
    def shock_end(self) -> int:
        """Last month of the temporary shock (0 if there is no shock).

        Recovery is counted from the end of the income reduction. A persistent
        expense increase (scenario C) does not postpone that point.
        """
        if self.income_drop_pct > 0 and self.income_drop_months > 0:
            return self.income_drop_months
        if self.expense_increase_pct > 0 and self.expense_duration_months > 0:
            return min(HORIZON_MONTHS,
                       self.expense_start_month + self.expense_duration_months - 1)
        return 0


def build_scenarios(shock: ShockParams) -> list[Scenario]:
    return [
        Scenario("A"),
        Scenario("B", shock.income_drop_pct, shock.income_drop_months),
        Scenario("C", shock.income_drop_pct, shock.income_drop_months,
                 shock.expense_increase_pct, shock.expense_start_month,
                 shock.expense_duration_months),
    ]
