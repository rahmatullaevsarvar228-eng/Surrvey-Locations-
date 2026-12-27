import { Landmark, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Chart, PALETTE } from "../components/charts";
import { Alert, AmountInput, Field, NumberInput, Panel, Stat, Table } from "../components/ui";
import { money } from "../format";
import { newLoan, signature, useStore } from "../state";
import type { Loan, LoanReport } from "../types";

function LoanCard({ loan, index, report }: { loan: Loan; index: number; report?: LoanReport }) {
  const { t, update } = useStore();
  const change = (p: Partial<Loan>) => update((d) => ({ ...d, loans: d.loans.map((l) => (l.id === loan.id ? { ...l, ...p } : l)) }));
  const warned = report?.issues.some((x) => x.severity === "warning");
  const schedule = report?.schedule;
  return (
    <Panel title={loan.name.trim() || `${t("loan")} ${index + 1}`}
      action={<button type="button" className="button subtle" onClick={() => update((d) => ({ ...d, loans: d.loans.filter((l) => l.id !== loan.id) }))}><Trash2 size={16} />{t("delete_loan")}</button>}>
      <div className="fields">
        <Field label={t("loan_name")}>{(id) => <div className="input"><input id={id} maxLength={100} autoComplete="off" value={loan.name} onChange={(e) => change({ name: e.target.value })} /></div>}</Field>
        <Field label={t("balance")}>{(id) => <AmountInput id={id} value={loan.balance} onChange={(balance) => change({ balance })} />}</Field>
        <Field label={t("annual_rate")}>{(id) => <NumberInput id={id} value={loan.annual_rate} min={0} max={500} onChange={(annual_rate) => change({ annual_rate })} />}</Field>
        <Field label={t("remaining_months")}>{(id) => <NumberInput id={id} integer value={loan.remaining_months} min={0} max={600} onChange={(remaining_months) => change({ remaining_months })} />}</Field>
        <Field label={t("monthly_payment")}>{(id) => <AmountInput id={id} value={loan.monthly_payment} onChange={(monthly_payment) => change({ monthly_payment })} />}</Field>
        <div className="computed">
          {report?.computed_payment != null && (
            <>
              <span>{t("calculated_payment")}</span>
              <strong>{money(report.computed_payment)} {t("uzs")}</strong>
              <button type="button" className="button" onClick={() => change({ monthly_payment: report.computed_payment! })}>{t("use_calculated")}</button>
            </>
          )}
        </div>
      </div>
      <details>
        <summary>{t("more_terms")}</summary>
        <div className="fields">
          <Field label={t("original_amount")}>{(id) => <AmountInput id={id} value={loan.original_amount} onChange={(original_amount) => change({ original_amount })} />}</Field>
          <Field label={t("next_date")}>{(id) => <div className="input"><input id={id} type="date" value={loan.next_payment_date} onChange={(e) => change({ next_payment_date: e.target.value })} /></div>}</Field>
          <Field label={t("fee_pct")}>{(id) => <NumberInput id={id} value={loan.prepayment_fee_pct} min={0} max={100} onChange={(prepayment_fee_pct) => change({ prepayment_fee_pct })} />}</Field>
          <Field label={t("fee_fixed")}>{(id) => <AmountInput id={id} value={loan.prepayment_fee_fixed} onChange={(prepayment_fee_fixed) => change({ prepayment_fee_fixed })} />}</Field>
        </div>
        <p className="hint">{t("schedule_type")}: {t("annuity")}</p>
      </details>
      {report?.issues.map((issue) => <Alert key={issue.text} kind={issue.severity}>{issue.text}</Alert>)}
      {warned && (
        <label className="check">
          <input type="checkbox" checked={loan.confirmed === signature(loan)} onChange={(e) => change({ confirmed: e.target.checked ? signature(loan) : null })} />
          {t("confirm_loan")}
        </label>
      )}
      {schedule && (
        <div className="stats inline">
          <Stat label={t("total_interest")} value={money(schedule.total_interest)} sub={t("uzs")} />
          <Stat label={t("balance_12")} value={money(schedule.balance_12)} sub={t("uzs")} />
          <Stat label={t("payoff_period")} value={String(schedule.months)} />
        </div>
      )}
    </Panel>
  );
}

export function Loans() {
  const { t, data, update, analysis } = useStore();
  const [selected, setSelected] = useState(0);
  const reportFor = (id: number) => analysis?.loans[analysis.loanIds.indexOf(id)];
  const scheduled = data.loans.flatMap((loan, i) => {
    const report = reportFor(loan.id);
    return report?.schedule ? [{ loan, name: report.name || `${t("loan")} ${i + 1}`, schedule: report.schedule }] : [];
  });
  const current = scheduled.find((s) => s.loan.id === selected) ?? scheduled[0];
  const add = () => update((d) => ({ ...d, loans: [...d.loans, newLoan()] }));
  const longest = Math.max(0, ...scheduled.map((s) => s.schedule.months));
  const sum = (pick: (s: (typeof scheduled)[number]) => number) => scheduled.reduce((a, s) => a + pick(s), 0);

  if (!data.loans.length)
    return (
      <div className="empty">
        <Landmark size={32} strokeWidth={1.5} aria-hidden="true" />
        <p>{t("no_loans")}</p>
        <button type="button" className="button primary" onClick={add}><Plus size={16} />{t("add_loan")}</button>
      </div>
    );

  return (
    <>
      {data.loans.map((loan, i) => <LoanCard key={loan.id} loan={loan} index={i} report={reportFor(loan.id)} />)}
      <button type="button" className="button primary start" onClick={add} disabled={data.loans.length >= 20}><Plus size={16} />{t("add_loan")}</button>
      {current && (
        <>
          <Panel title={t("full_cost")} flush>
            <Table head={[t("loan_name"), t("total_interest"), t("balance_12"), t("payoff_period")]}
              rows={[
                ...scheduled.map((s) => [s.name, s.schedule.total_interest, s.schedule.balance_12, String(s.schedule.months)]),
                ...(scheduled.length > 1 ? [[t("total"), sum((s) => s.schedule.total_interest), sum((s) => s.schedule.balance_12), String(longest)]] : []),
              ]} />
          </Panel>
          <Panel>
            <Chart title={t("ch_debt")} series={scheduled.map((s, i) => ({
              name: s.name, color: PALETTE[i % PALETTE.length],
              values: Array.from({ length: longest + 1 }, (_, m) => (m === 0 ? s.loan.balance : (s.schedule.rows[m - 1]?.closing_balance ?? 0))),
            }))} />
          </Panel>
          <Panel title={t("schedule")} flush action={
            <select aria-label={t("loan_name")} value={current.loan.id} onChange={(e) => setSelected(Number(e.target.value))}>
              {scheduled.map((s) => <option key={s.loan.id} value={s.loan.id}>{s.name}</option>)}
            </select>}>
            <Table scroll head={[t("month"), t("balance"), t("col_interest"), t("col_debt"), t("col_debt_balance")]}
              rows={current.schedule.rows.map((r) => [String(r.month), r.opening_balance, r.interest, r.payment, r.closing_balance])} />
          </Panel>
        </>
      )}
    </>
  );
}
