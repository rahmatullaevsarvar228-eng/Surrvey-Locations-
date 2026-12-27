import type { Expense, Loan } from "./types";

/** Words that suggest an expense is really a loan payment. A heuristic, not proof. */
const LOAN_WORDS = /kredit|кредит|loan|ipotek|ипотек|mortgage|рассрочк|nasiya|насия|qarz|қарз|долг(?!оср|овр)|debt/i;

/**
 * Expenses that may repeat a payment already entered under loans: the name mentions
 * a loan, or the amount equals the monthly payment of an outstanding loan.
 * Reads the inputs only; calculations do not use the result.
 */
export function possibleLoanExpenses(expenses: Expense[], loans: Loan[], nameOf: (e: Expense) => string): Expense[] {
  const payments = new Set(loans.filter((l) => l.balance > 0 && l.monthly_payment > 0).map((l) => l.monthly_payment));
  return expenses.filter((e) => e.amount > 0 && (LOAN_WORDS.test(nameOf(e)) || payments.has(e.amount)));
}
