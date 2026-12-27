import { RotateCcw } from "lucide-react";
import { useState } from "react";
import { Chart, PALETTE } from "../components/charts";
import { Gate } from "../components/Gate";
import { Panel, Segmented, Slider, Table } from "../components/ui";
import { DEFAULT_SHOCK, useStore } from "../state";
import type { Shock } from "../types";
import { cashSeries } from "./Dashboard";

export function Stress() {
  const { t, data, patch, analysis } = useStore();
  const [code, setCode] = useState<"A" | "B" | "C">("B");
  const set = (p: Partial<Shock>) => patch({ shock: { ...data.shock, ...p } });
  const s = data.shock;
  return (
    <>
      <Panel title={t("shock_params")} action={<button type="button" className="button subtle" onClick={() => patch({ shock: { ...DEFAULT_SHOCK } })}><RotateCcw size={16} />{t("reset_defaults")}</button>}>
        <div className="sliders">
          <Slider label={t("income_drop")} value={s.income_drop_pct} min={0} max={100} step={5} unit="%" onChange={(income_drop_pct) => set({ income_drop_pct })} />
          <Slider label={t("income_months")} value={s.income_drop_months} min={0} max={12} onChange={(income_drop_months) => set({ income_drop_months })} />
          <Slider label={t("expense_up")} value={s.expense_increase_pct} min={0} max={100} step={5} unit="%" onChange={(expense_increase_pct) => set({ expense_increase_pct })} />
          <Slider label={t("expense_start")} value={s.expense_start_month} min={1} max={12} onChange={(expense_start_month) => set({ expense_start_month })} />
          <Slider label={t("expense_duration")} value={s.expense_duration_months} min={1} max={12} onChange={(expense_duration_months) => set({ expense_duration_months })} />
        </div>
        <dl className="descriptions">
          {analysis?.scenario_info.map((i) => <div key={i.code}><dt>{i.name}</dt><dd>{i.description}</dd></div>)}
        </dl>
      </Panel>

      <Gate>
        {(a, results) => {
          const names = a.scenario_info.map((i) => i.name);
          const index = "ABC".indexOf(code);
          const r = results.scenarios[index];
          const column = (key: "essential" | "discretionary" | "debt_payment" | "income") => r.months.map((m) => m[key]);
          const flat = (v: number) => Array(13).fill(v);
          return (
            <>
              <Panel title={t("overview")} flush>
                <Table head={[t("metric"), ...names]} rows={results.overview} />
                <p className="note">{t("no_prepay_note")}</p>
              </Panel>
              <Panel><Chart title={t("ch_cash")} series={cashSeries(results.scenarios, a.scenario_info)} /></Panel>
              <Segmented label={t("scenario")} value={code} onChange={setCode} options={a.scenario_info.map((i) => ({ value: i.code, label: i.name }))} />
              <div className="columns">
                <Panel>
                  <Chart title={t("ch_income")} start={1} stacked series={[
                    { name: t("col_essential"), values: column("essential"), color: "#2a78d6", type: "bar" },
                    { name: t("col_discretionary"), values: column("discretionary"), color: "#9ec5f4", type: "bar" },
                    { name: t("col_debt"), values: column("debt_payment"), color: "#eb6834", type: "bar" },
                    { name: t("col_income"), values: column("income"), color: "#0e1726" },
                  ]} />
                </Panel>
                <Panel>
                  <Chart title={t("ch_recovery")} series={[
                    { name: t("available_savings"), values: r.series.cash, color: PALETTE[0] },
                    { name: t("total_savings"), values: r.series.total_savings, color: PALETTE[3] },
                    { name: t("initial_level"), values: flat(r.initial_cash), color: "#667085", dash: "2 3" },
                    { name: t("reserve_target"), values: flat(r.reserve_target), color: "#eb6834", dash: "7 4" },
                  ]} />
                </Panel>
              </div>
              {data.loans.length > 0 && (
                <Panel>
                  <Chart title={t("ch_debt")} series={data.loans.map((loan, i) => ({
                    name: a.loans[i]?.name ?? loan.name, color: PALETTE[i % PALETTE.length],
                    values: [loan.balance, ...r.months.map((m) => m.loan_balances[i] ?? 0)],
                  }))} />
                </Panel>
              )}
              <Panel title={t("monthly_detail")} flush>
                <Table head={["month", "col_income", "col_essential", "col_discretionary", "col_debt", "col_interest", "col_flow", "col_begin", "col_prepay", "col_fees", "col_end", "col_deficit", "col_total_savings", "col_debt_balance"].map((k) => t(k))}
                  rows={r.months.map((m) => [String(m.month), m.income, m.essential, m.discretionary, m.debt_payment, m.interest, m.cash_flow, m.beginning_cash, m.prepayment, m.fees, m.ending_cash, m.deficit, m.total_savings, m.debt_balance])} />
              </Panel>
            </>
          );
        }}
      </Gate>
    </>
  );
}
