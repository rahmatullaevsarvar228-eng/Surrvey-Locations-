export type Lang = "en" | "ru" | "uz";

export interface Expense { id: number; key: string; name: string | null; amount: number; essential: boolean }

export interface Loan {
  id: number; name: string; balance: number; annual_rate: number; monthly_payment: number;
  remaining_months: number; original_amount: number; next_payment_date: string;
  prepayment_fee_pct: number; prepayment_fee_fixed: number;
  /** the values the warning was confirmed for */
  confirmed: string | null;
}

export interface Shock {
  income_drop_pct: number; income_drop_months: number; expense_increase_pct: number;
  expense_start_month: number; expense_duration_months: number;
}

export interface Inputs {
  members: number; main_income: number; additional_income: number; other_income: number;
  irregular_income: number; include_irregular: boolean; expenses: Expense[];
  available_savings: number; protected_savings: number; reserve_months: number; loans: Loan[];
  shock: Shock; buffer_auto: boolean; cash_buffer: number;
}

export interface Totals {
  income: number; essential: number; discretionary: number; expenses: number; debt_payments: number;
  cash_flow: number; debt: number; debt_burden: number | null; savings: number; reserve_target: number;
  total_coverage: number | null; available_coverage: number | null; reserve_in_months: number | null;
  default_buffer: number;
}

export interface LoanReport {
  name: string; computed_payment: number | null;
  issues: { severity: "error" | "warning" | "info"; text: string }[];
  schedule: null | {
    total_interest: number; balance_12: number; months: number;
    rows: { month: number; opening_balance: number; interest: number; principal: number; payment: number; closing_balance: number }[];
  };
}

export interface MonthRecord {
  month: number; income: number; essential: number; discretionary: number; debt_payment: number;
  interest: number; cash_flow: number; beginning_cash: number; prepayment: number; fees: number;
  ending_cash: number; deficit: number; total_savings: number; debt_balance: number; loan_balances: number[];
}

export interface Series { cash: number[]; total_savings: number[]; debt: number[] }

export interface ScenarioResult {
  code: "A" | "B" | "C";
  summary: {
    cash_end: number; min_cash: number; total_deficit: number; months_with_deficit: number;
    first_deficit_month: number | null; remaining_debt: number;
  };
  months: MonthRecord[];
  series: Series;
  reserve_target: number;
  initial_cash: number;
}

export interface Analysis {
  totals: Totals;
  loans: LoanReport[];
  blocked: string[];
  empty: boolean;
  scenario_info: { code: "A" | "B" | "C"; name: string; description: string }[];
  results: null | {
    scenarios: ScenarioResult[];
    overview: string[][];
    insights: string[];
    strategies: Record<string, { rows: string[][]; runs: { strategy: string; series: Series; loan_balances: number[][] }[] }>;
    tradeoffs: string[];
    strategy_names: string[];
  };
  /** ids of the loans this answer was calculated for */
  loanIds: number[];
}
