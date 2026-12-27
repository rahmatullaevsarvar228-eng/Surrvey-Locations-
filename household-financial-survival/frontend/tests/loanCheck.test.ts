import assert from "node:assert/strict";
import { test } from "node:test";
import { possibleLoanExpenses } from "../src/loanCheck.ts";
import type { Expense, Loan } from "../src/types.ts";

const expense = (name: string, amount: number): Expense => ({ id: amount, key: "new_category", name, amount, essential: true });
const loan = (monthly_payment: number, balance = 12_000_000): Loan => ({
  id: monthly_payment, name: "L", balance, annual_rate: 24, monthly_payment, remaining_months: 12,
  original_amount: 0, next_payment_date: "", prepayment_fee_pct: 0, prepayment_fee_fixed: 0, confirmed: null,
});
const found = (expenses: Expense[], loans: Loan[]) => possibleLoanExpenses(expenses, loans, (e) => e.name ?? "").map((e) => e.name);

test("information state: nothing looks like a loan payment", () => {
  assert.deepEqual(found([expense("Food", 2_000_000), expense("Долгосрочная аренда", 3_000_000)], [loan(1_134_715)]), []);
  assert.deepEqual(found([], []), []);
});

test("warning state: a loan word in the name, in any language, with or without loans", () => {
  for (const name of ["Car loan", "Кредит банку", "Ипотека", "Рассрочка за телефон", "Отдать долг", "Kredit to‘lovi", "Qarz", "Nasiya", "Қарз"])
    assert.deepEqual(found([expense(name, 500_000)], []), [name], name);
});

test("warning state: several loans, each matching expense is listed", () => {
  const loans = [loan(1_134_715), loan(800_000)];
  assert.deepEqual(found([expense("Phone", 800_000), expense("Food", 2_000_000), expense("Car", 1_134_715)], loans), ["Phone", "Car"]);
});

test("identical payments: every expense with that amount is listed", () => {
  const loans = [loan(800_000), loan(800_000)];
  assert.deepEqual(found([expense("Phone", 800_000), expense("School", 800_000)], loans), ["Phone", "School"]);
});

test("a false positive is possible: an ordinary expense equal to a payment", () => {
  assert.deepEqual(found([expense("Rent", 800_000)], [loan(800_000)]), ["Rent"]);
});

test("not detected: neutral name and a slightly different amount", () => {
  for (const amount of [1_134_714, 1_134_716, 1_135_000, 1_100_000])
    assert.deepEqual(found([expense("Monthly transfer", amount)], [loan(1_134_715)]), []);
});

test("zero amounts and repaid loans are ignored; inputs are not changed", () => {
  const expenses = Object.freeze([Object.freeze(expense("Credit", 0)), Object.freeze(expense("Rent", 800_000))]) as Expense[];
  const loans = Object.freeze([Object.freeze(loan(800_000, 0))]) as Loan[];
  assert.deepEqual(found(expenses, loans), []);
});
