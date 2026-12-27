import { useState } from "react";
import { Chart, PALETTE } from "../components/charts";
import { Gate } from "../components/Gate";
import { Alert, AmountInput, Field, Panel, Segmented, Switch, Table } from "../components/ui";
import { money } from "../format";
import { useStore } from "../state";

export function Strategy() {
  const { t, data, patch } = useStore();
  const [code, setCode] = useState<"A" | "B" | "C">("A");
  const colors = [PALETTE[0], PALETTE[2]];
  return (
    <>
      <div className="columns">
        {["reserve_first", "debt_first"].map((key, i) => (
          <Panel key={key}>
            <h2 className="keyed"><span className="swatch" style={{ background: colors[i] }} />{t(key)}</h2>
            <p className="muted">{t(`${key}_desc`)}</p>
          </Panel>
        ))}
      </div>
      <Gate>
        {(a, results) => {
          const names = results.strategy_names;
          const strategy = results.strategies[code];
          return (
            <>
              <Panel>
                <Switch label={t("buffer_auto")} checked={data.buffer_auto} onChange={(buffer_auto) => patch({ buffer_auto })} />
                {data.buffer_auto
                  ? <p className="hint">{t("buffer_default", { value: money(a.totals.default_buffer) })}</p>
                  : <div className="narrow"><Field label={t("cash_buffer")}>{(id) => <AmountInput id={id} value={data.cash_buffer} onChange={(cash_buffer) => patch({ cash_buffer })} />}</Field></div>}
              </Panel>
              {!data.loans.length && <Alert kind="info">{t("no_loans_strategy")}</Alert>}
              <Segmented label={t("scenario")} value={code} onChange={setCode} options={a.scenario_info.map((i) => ({ value: i.code, label: i.name }))} />
              <Panel flush><Table head={[t("metric"), ...names]} rows={strategy.rows} /></Panel>
              <div className={data.loans.length ? "columns" : ""}>
                <Panel><Chart title={t("ch_cash")} series={strategy.runs.map((run, i) => ({ name: names[i], values: run.series.cash, color: colors[i], dash: i ? "7 4" : undefined }))} /></Panel>
                {data.loans.length > 0 && (
                  <Panel><Chart title={t("ch_debt")} series={strategy.runs.map((run, i) => ({ name: names[i], values: run.series.debt, color: colors[i], dash: i ? "7 4" : undefined }))} /></Panel>
                )}
              </div>
              <Panel title={t("tradeoffs")}>
                <ul className="insights">{results.tradeoffs.map((line) => <li key={line}>{line}</li>)}</ul>
                <p className="hint">{t("tradeoff_note")}</p>
              </Panel>
            </>
          );
        }}
      </Gate>
    </>
  );
}
