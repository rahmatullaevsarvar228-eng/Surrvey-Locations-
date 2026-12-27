import { Chart, CompareBars, SCENARIO } from "../components/charts";
import { Gate } from "../components/Gate";
import { Meter, Panel, Stat, Table } from "../components/ui";
import { money } from "../format";
import { useStore } from "../state";
import type { Analysis, ScenarioResult, Totals } from "../types";

const DASH: Record<string, string | undefined> = { A: undefined, B: "7 4", C: "2 3" };

export function cashSeries(scenarios: ScenarioResult[], info: Analysis["scenario_info"]) {
  return scenarios.map((s, i) => ({ name: info[i].name, values: s.series.cash, color: SCENARIO[s.code], dash: DASH[s.code] }));
}

/** Twelve months per scenario: the direct answer to "will the money last". */
function Runway({ scenario, name }: { scenario: ScenarioResult; name: string }) {
  const { t } = useStore();
  const { summary: s, months } = scenario;
  const short = s.months_with_deficit > 0;
  return (
    <article className={short ? "runway short" : "runway"}>
      <div className="runway-name">
        <h3>{name}</h3>
        <p>{short ? t("state_short", { m: s.first_deficit_month! }) : t("state_ok")}</p>
      </div>
      <ol className="months">
        {months.map((m) => {
          const missing = m.deficit > 0.005;
          const state = missing ? `${t("runway_key_short")} ${money(m.deficit)}` : `${t("col_end")} ${money(m.ending_cash)}`;
          const label = t("runway_month", { m: m.month, state });
          return <li key={m.month} className={missing ? "short" : ""} title={label} aria-label={label}>{m.month}</li>;
        })}
      </ol>
      <dl className="runway-figure">
        <dt>{short ? t("total_deficit") : t("cash_end")}</dt>
        <dd>{money(short ? s.total_deficit : s.cash_end)}</dd>
      </dl>
    </article>
  );
}

/** Where the monthly income goes. */
export function Budget({ totals }: { totals: Totals }) {
  const { t } = useStore();
  const out = totals.expenses + totals.debt_payments;
  const scale = Math.max(totals.income, out, 1);
  const parts = [
    { label: t("essential_expenses"), value: totals.essential, color: "#2a78d6" },
    { label: t("discretionary_expenses"), value: totals.discretionary, color: "#9ec5f4" },
    { label: t("col_debt"), value: totals.debt_payments, color: "#eb6834" },
  ];
  const short = totals.cash_flow < 0;
  return (
    <div className="budget">
      <div className="budget-total">
        <span>{t("total_income")}</span>
        <strong>{money(totals.income)}</strong>
      </div>
      <div className="stack" aria-hidden="true">
        {parts.map((p) => <i key={p.label} style={{ width: `${(p.value / scale) * 100}%`, background: p.color }} />)}
      </div>
      <dl>
        {parts.map((p) => (
          <div key={p.label}><dt><span className="swatch" style={{ background: p.color }} />{p.label}</dt><dd>{money(p.value)}</dd></div>
        ))}
        <div className={short ? "result bad" : "result good"}>
          <dt>{short ? t("missing_cash") : t("free_cash")}</dt>
          <dd>{money(Math.abs(totals.cash_flow))}</dd>
        </div>
      </dl>
    </div>
  );
}

export function Dashboard() {
  const { t } = useStore();
  return (
    <Gate>
      {(analysis, results) => {
        const { totals } = analysis;
        const names = analysis.scenario_info.map((s) => s.name);
        const metric = (key: "cash_end" | "min_cash" | "total_deficit" | "remaining_debt") => ({ label: t(key), values: results.scenarios.map((s) => s.summary[key]) });
        return (
          <>
            <Panel title={t("runway")} flush className="hero"
              action={<ul className="legend key"><li><span className="swatch ok" />{t("runway_key_ok")}</li><li><span className="swatch bad" />{t("runway_key_short")}</li></ul>}>
              {results.scenarios.map((s, i) => <Runway key={s.code} scenario={s} name={names[i]} />)}
            </Panel>

            <div className="stats">
              <Stat label={t("monthly_cash_flow")} value={money(totals.cash_flow)} sub={t("uzs")} tone={totals.cash_flow < 0 ? "bad" : "good"} hint={t("help_flow")} />
              <Stat label={t("available_savings")} value={money(analysis.results!.scenarios[0].initial_cash)} sub={t("uzs")} hint={t("available_help")} />
              <Stat label={t("protected_savings")} value={money(totals.savings - results.scenarios[0].initial_cash)} sub={t("uzs")} hint={t("protected_help")} />
              <Stat label={t("total_debt")} value={money(totals.debt)} sub={`${t("debt_burden")}: ${totals.debt_burden === null ? t("na") : `${totals.debt_burden.toFixed(1)}%`}`} hint={t("help_debt")} />
            </div>

            <div className="columns">
              <Panel title={t("monthly_budget")}><Budget totals={totals} /></Panel>
              <Panel title={t("reserve")}>
                <Stat label={t("reserve_target")} value={money(totals.reserve_target)} sub={t("uzs")} />
                <Meter label={t("total_coverage")} share={totals.total_coverage} na={t("na")} />
                <Meter label={t("available_coverage")} share={totals.available_coverage} na={t("na")} />
                <p className="hint">{t("reserve_in_months")}: {totals.reserve_in_months === null ? t("na") : `${totals.reserve_in_months.toFixed(1)} ${t("months_unit")}`}</p>
              </Panel>
            </div>

            <Panel><Chart title={t("ch_cash")} series={cashSeries(results.scenarios, analysis.scenario_info)} /></Panel>

            <div className="columns">
              <Panel title={t("ch_compare")}>
                <CompareBars names={names} colors={results.scenarios.map((s) => SCENARIO[s.code])}
                  groups={[metric("cash_end"), metric("min_cash"), metric("total_deficit"), metric("remaining_debt")]} />
              </Panel>
              <Panel title={t("insights")}>
                <ul className="insights">{results.insights.map((line) => <li key={line}>{line}</li>)}</ul>
              </Panel>
            </div>

            <Panel title={t("overview")} flush>
              <Table head={[t("metric"), ...names]} rows={results.overview} />
              <p className="note">{t("no_prepay_note")}</p>
            </Panel>
          </>
        );
      }}
    </Gate>
  );
}
