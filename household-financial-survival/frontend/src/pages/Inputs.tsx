import { Plus, Trash2 } from "lucide-react";
import { Alert, AmountInput, Field, Meter, Panel, Stat, Stepper, Switch } from "../components/ui";
import { money } from "../format";
import { possibleLoanExpenses } from "../loanCheck";
import { newId, useStore } from "../state";
import type { Expense } from "../types";
import { Budget } from "./Dashboard";

export function Profile() {
  const { t, data, patch } = useStore();
  return (
    <Panel className="narrow">
      <Field label={t("members")}>{(id) => <Stepper id={id} value={data.members} min={1} max={50} onChange={(members) => patch({ members })} />}</Field>
    </Panel>
  );
}

/** Loan payments are entered on the loans page; the same payment among expenses is counted twice. */
function LoanPaymentWarning() {
  const { t, data } = useStore();
  const suspects = possibleLoanExpenses(data.expenses, data.loans, (e) => e.name ?? t(e.key));
  if (!suspects.length) return <Alert kind="info">{t("warn_loan_once")}</Alert>;
  const names = suspects.map((e) => (e.name ?? t(e.key)).trim() || money(e.amount));
  return <Alert kind="warning">{t("warn_loan_duplicate")} {names.join(", ")}</Alert>;
}

function ExpenseList({ essential }: { essential: boolean }) {
  const { t, data, update } = useStore();
  const rows = data.expenses.filter((e) => e.essential === essential);
  const change = (id: number, p: Partial<Expense>) => update((d) => ({ ...d, expenses: d.expenses.map((e) => (e.id === id ? { ...e, ...p } : e)) }));
  return (
    <Panel title={t(essential ? "essential" : "discretionary")} action={<strong className="sum">{money(rows.reduce((a, e) => a + e.amount, 0))}</strong>}>
      <ul className="expenses">
        {rows.map((e) => {
          const name = e.name ?? t(e.key);
          return (
            <li key={e.id}>
              <input className="name" aria-label={t("cat_name")} maxLength={100} value={name} onChange={(ev) => change(e.id, { name: ev.target.value })} />
              <AmountInput label={`${name}, ${t("amount")}`} value={e.amount} onChange={(amount) => change(e.id, { amount })} />
              <button type="button" className="icon" aria-label={`${t("delete_category")}: ${name}`} title={t("delete_category")}
                onClick={() => update((d) => ({ ...d, expenses: d.expenses.filter((x) => x.id !== e.id) }))}><Trash2 size={16} /></button>
            </li>
          );
        })}
      </ul>
      <button type="button" className="button subtle" disabled={data.expenses.length >= 100}
        onClick={() => update((d) => ({ ...d, expenses: [...d.expenses, { id: newId(), key: "new_category", name: null, amount: 0, essential }] }))}>
        <Plus size={16} />{t("add_category")}
      </button>
    </Panel>
  );
}

export function Income() {
  const { t, data, patch, analysis } = useStore();
  return (
    <div className="with-aside">
      <div className="stack-v">
        <Panel title={t("income")}>
          <div className="fields">
            {(["main_income", "additional_income", "other_income", "irregular_income"] as const).map((key) => (
              <Field key={key} label={t(key)}>{(id) => <AmountInput id={id} value={data[key]} onChange={(v) => patch({ [key]: v })} />}</Field>
            ))}
          </div>
          <Switch label={t("include_irregular")} checked={data.include_irregular} onChange={(include_irregular) => patch({ include_irregular })} />
        </Panel>
        <LoanPaymentWarning />
        <ExpenseList essential />
        <ExpenseList essential={false} />
      </div>
      {analysis && (
        <aside className="summary">
          <Panel title={t("monthly_budget")}><Budget totals={analysis.totals} /></Panel>
        </aside>
      )}
    </div>
  );
}

export function Savings() {
  const { t, data, patch, analysis } = useStore();
  const totals = analysis?.totals;
  return (
    <div className="with-aside">
      <Panel>
        <div className="fields">
          <Field label={t("available_savings")} hint={t("available_help")}>{(id) => <AmountInput id={id} value={data.available_savings} onChange={(available_savings) => patch({ available_savings })} />}</Field>
          <Field label={t("protected_savings")} hint={t("protected_help")}>{(id) => <AmountInput id={id} value={data.protected_savings} onChange={(protected_savings) => patch({ protected_savings })} />}</Field>
          <Field label={t("reserve_months")}>{(id) => <Stepper id={id} value={data.reserve_months} min={1} max={36} onChange={(reserve_months) => patch({ reserve_months })} />}</Field>
        </div>
      </Panel>
      {totals && (
        <aside className="summary">
          <Panel title={t("reserve")}>
            <Stat label={t("total_savings")} value={money(totals.savings)} sub={t("uzs")} />
            <Stat label={t("reserve_target")} value={money(totals.reserve_target)} sub={`${data.reserve_months} ${t("reserve_formula")}`} />
            <Meter label={t("total_coverage")} share={totals.total_coverage} na={t("na")} />
            <Meter label={t("available_coverage")} share={totals.available_coverage} na={t("na")} />
            <p className="hint">{t("reserve_in_months")}: {totals.reserve_in_months === null ? t("na") : `${totals.reserve_in_months.toFixed(1)} ${t("months_unit")}`}</p>
          </Panel>
        </aside>
      )}
    </div>
  );
}
